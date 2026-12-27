#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""نشر الموقع مع تحقّق بعد النشر، لا نشر أعمى.

ما يفعله:
 1. ينسخ publish/ إلى مستودع النشر، **بلا** مسح ما لم يبنه الموقع: .git وworkers
    وdocs وtools. (نسخة سابقة مسحت docs وtools من المستودع لأن المرآة لا تعرفها.)
 2. يلتزم ويدفع إن كان هناك تغيير.
 3. ينتظر GitHub Pages ثم **يتحقّق**: الجذر 200، وثلاثة ملفات تحت /docs/ تعود 200
    وبمحتوى غير فارغ، ووسم البناء على الصفحة الحية يطابق وسم publish/ المحلي.
    أي إخفاق يخرج بغير صفر ويطبع ما فشل — فلا يمرّ نشر ناقص بصمت.

الاستخدام: python3 tools/publish.py [--no-push] [--timeout 300]
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PUBLISH = os.path.join(os.path.dirname(ROOT), "publish")
REPO = os.environ.get("MIDEX_REPO", os.path.join(os.path.dirname(ROOT), "repo-fresh"))
KEY = "/home/sandbox/midex-key"
SITE = "https://ahmed-fox873.github.io/midex-py/"
DOCS = ["docs/catalogue.json", "docs/checks.json", "docs/check-results.json"]


def run(cmd, cwd=None, env=None, check=True):
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if check and r.returncode != 0:
        print(r.stdout[-1500:])
        print(r.stderr[-1500:])
        raise SystemExit("failed: %s" % " ".join(cmd))
    return r


def local_stamp():
    html = open(os.path.join(PUBLISH, "index.html"), encoding="utf-8").read()
    m = re.search(r'window\.MX_BUILD_STAMP = "([^"]+)"', html)
    if not m:
        raise SystemExit("publish/index.html has no MX_BUILD_STAMP")
    return m.group(1)


def mirror():
    cmd = ["rsync", "-a", "--delete",
           "--exclude", ".git/", "--exclude", "workers/", "--exclude", "docs/", "--exclude", "tools/",
           PUBLISH + "/", REPO + "/"]
    run(cmd)
    for keep in ("workers", "docs", "tools"):
        p = os.path.join(REPO, keep)
        if not os.path.isdir(p):
            raise SystemExit("mirror removed %s/ from the repo — refusing to continue" % keep)


def sync_docs():
    """docs/ is repo content too: catalogue, specs and the results file."""
    src = os.path.join(ROOT, "docs")
    dst = os.path.join(REPO, "docs")
    if not os.path.isdir(src):
        return
    os.makedirs(dst, exist_ok=True)
    run(["rsync", "-a", src + "/", dst + "/"])


def sync_tools():
    """tools/ is not part of the site but is part of the repo: copy it explicitly."""
    src = os.path.join(ROOT, "tools")
    dst = os.path.join(REPO, "tools")
    if not os.path.isdir(src):
        return
    os.makedirs(dst, exist_ok=True)
    run(["rsync", "-a", "--exclude", "__pycache__/", src + "/", dst + "/"])


def commit_push(do_push):
    run(["git", "add", "-A"], cwd=REPO)
    st = run(["git", "status", "--porcelain"], cwd=REPO).stdout.strip()
    if st:
        run(["git", "-c", "user.email=agent@local", "-c", "user.name=agent",
             "commit", "-q", "-m", "publish " + local_stamp()], cwd=REPO)
    else:
        print("— nothing to commit")
    if do_push:
        env = dict(os.environ, GIT_SSH_COMMAND="ssh -i %s -o IdentitiesOnly=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null" % KEY)
        run(["git", "push", "-q", "origin", "main"], cwd=REPO, env=env)


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"user-agent": "midex-publish-check/1.0", "cache-control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def verify(deadline):
    """لا يقول «نُشر» حتى تعود الملفات ووسم البناء من الموقع نفسه."""
    want = local_stamp()
    last = {}
    while time.time() < deadline:
        ok = True
        problems = []
        try:
            st, body = fetch(SITE + "?cachebust=%d" % int(time.time()))
            last["/"] = st
            if st != 200:
                ok = False; problems.append("root %s" % st)
            text = body.decode("utf-8", "replace")
            m = re.search(r'window\.MX_BUILD_STAMP = "([^"]+)"', text)
            live = m.group(1) if m else None
            last["stamp"] = live
            if live != want:
                ok = False; problems.append("live stamp %s != %s" % (live, want))
        except Exception as e:
            ok = False; problems.append("root fetch: %s" % e)
        for rel in DOCS:
            try:
                st, body = fetch(SITE + rel + "?cb=%d" % int(time.time()))
                want_sha = hashlib.sha256(open(os.path.join(REPO, rel), "rb").read()).hexdigest()[:12]
                got_sha = hashlib.sha256(body).hexdigest()[:12]
                last[rel] = (st, len(body), got_sha == want_sha)
                if st != 200 or len(body) < 20:
                    ok = False; problems.append("%s -> %s (%d bytes)" % (rel, st, len(body)))
                elif got_sha != want_sha:
                    ok = False; problems.append("%s served a stale body (%s != %s)" % (rel, got_sha, want_sha))
            except urllib.error.HTTPError as e:
                ok = False; last[rel] = e.code; problems.append("%s -> HTTP %s" % (rel, e.code))
            except Exception as e:
                ok = False; problems.append("%s fetch: %s" % (rel, e))
        if ok:
            print("verified live:", want)
            print("  docs:", {k: v for k, v in last.items() if k.startswith("docs/")})
            return True
        print("waiting:", "; ".join(problems))
        time.sleep(15)
    print("POST-PUBLISH CHECK FAILED:", json.dumps(last, ensure_ascii=False))
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--no-guard", action="store_true", help="تخطّي حارس الغياب الكاذب (للطوارئ فقط)")
    a = ap.parse_args()
    if not os.path.isdir(PUBLISH):
        raise SystemExit("no publish dir")
    stamp = local_stamp()
    print("publishing", stamp)
    mirror()
    sync_docs()
    sync_tools()
    commit_push(not a.no_push)
    # حارس الغياب الكاذب: قبل أن يُعلن النشر، اسأل Overpass نفس السؤال على أماكن
    # عشوائية. «لا يوجد» على بيانات موجودة أسوأ من رقم خاطئ، فلا يمرّ بصمت.
    if not a.no_guard and not a.no_push:
        print("zeroguard: checking for false absences")
        # ثلاث محاولات على الأكثر. السحب التي عجزت كلها عن الجلب لا تُقرأ نجاحًا:
        # «0 فاشل» بلا مقارنة واحدة ثقة كاذبة، وهي أسوأ من غياب الحارس. إن لم
        # تُقارن سحبة واحدة بعد المحاولات، لا يُنشر افتراضيًا.
        rc, attempts = 3, 0
        while attempts < 3:
            attempts += 1
            g = subprocess.run(["python3", os.path.join(HERE, "zeroguard.py"), "--draws", "3"],
                               capture_output=True, text=True)
            for ln in [ln for ln in g.stdout.strip().split("\n") if ln.strip()][-4:]:
                print("  " + ln)
            rc = g.returncode
            if rc != 3:
                break
            print("  zeroguard: attempt %d/3 could not compare a single draw (fetch failed) — retrying" % attempts)
            time.sleep(5)
        if rc == 1:
            print("zeroguard FAILED: the site said \"none\" where Overpass has features")
            return 1
        if rc == 3:
            print("zeroguard INCONCLUSIVE after %d attempts: no draw compared, so nothing was verified." % attempts)
            print("  The data source is failing, not the site. Refusing to publish a guard pass that did not happen.")
            print("  If you have another way to verify, publish with --no-guard and say the guard did not run.")
            return 1
    # بوابة الأماكن: أسماء في أكثر من بلد، وقاعدة أن الكثافة لا تُطبع على دولة
    # أو محافظة أو دائرة. فحص جرى مرة واحدة ليس فحصًا.
    if not a.no_guard and not a.no_push:
        print("placecheck: ambiguous names and density extent")
        pc = subprocess.run(["python3", os.path.join(HERE, "placecheck.py"), SITE, "--quick"],
                            capture_output=True, text=True)
        for ln in [ln for ln in pc.stdout.strip().split("\n") if ln.strip()][-6:]:
            print("  " + ln)
        if pc.returncode != 0:
            print("placecheck FAILED: a place resolved to the wrong country, or a density was printed over a unit that is not a settlement")
            return 1
    if a.no_push:
        print("— push skipped, not verifying live")
        return 0
    return 0 if verify(time.time() + a.timeout) else 1


if __name__ == "__main__":
    sys.exit(main())
