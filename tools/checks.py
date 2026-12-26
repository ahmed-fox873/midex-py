#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Midex check harness — يشغّل فحوص المنصة المرجعية B1..B15 ويقارنها بالمعلوم.

الفكرة: الفحص الموصوف في الفهرس ليس فحصًا حتى يُنفَّذ ويُخزَّن ناتجه.
هذا الملف يقرأ المواصفة من docs/checks.json، ينادي تنفيذًا في tools/checks/،
يقارن القياس بالمعلوم داخل السماحية المعلنة، ويكتب docs/check-results.json
ومعه بصمة: نسخة البيانات (بصمة الملفات)، نسخة المنتج (commit الموقع)،
نسخة الكود (بصمة هذا الملف وملف التنفيذ). لا «نجح» بلا أرقام.

الاستخدام:
  python3 tools/checks.py            # كل الفحوص
  python3 tools/checks.py --only B2  # فحص واحد
  python3 tools/checks.py --list     # ما هو منفَّذ وما ليس بعد
  python3 tools/checks.py --json     # الناتج JSON
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPECS = os.path.join(ROOT, "docs", "checks.json")
RESULTS = os.path.join(ROOT, "docs", "check-results.json")
IMPL_DIR = os.path.join(HERE, "checks")


def sha(path, limit=None):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()[:16]


def product_version():
    """نسخة المنتج: آخر commit في المستودع، وإن لم يوجد فبصمة ملفات البناء."""
    for repo in (os.environ.get("MIDEX_REPO", ""), os.path.dirname(ROOT), os.path.join(os.path.dirname(ROOT), "repo-fresh"), ROOT):
        if not repo:
            continue
        try:
            out = subprocess.run(["git", "-C", repo, "rev-parse", "--short", "HEAD"],
                                 capture_output=True, text=True, timeout=10)
            if out.returncode == 0 and out.stdout.strip():
                return {"kind": "git", "repo": repo, "commit": out.stdout.strip()}
        except Exception:
            pass
    files = {}
    for rel in ("index.html", "app.css"):
        p = os.path.join(ROOT, rel)
        if os.path.exists(p):
            files[rel] = sha(p)
    js = os.path.join(ROOT, "js")
    if os.path.isdir(js):
        for name in sorted(os.listdir(js)):
            if name.endswith(".js"):
                files["js/" + name] = sha(os.path.join(js, name))
    return {"kind": "files", "files": files}


def parse_tolerance(text):
    """يحوّل نصّ السماحية إلى شكل قابل للمقارنة. لا يخمّن: ما لا يفهمه يُقال."""
    t = (text or "").strip()
    m = re.search(r"±\s*([\d.]+)\s*%", t)
    if m:
        return {"kind": "rel", "value": float(m.group(1)) / 100.0, "raw": t}
    m = re.search(r"±\s*([\d.]+)", t)
    if m:
        return {"kind": "abs", "value": float(m.group(1)), "raw": t}
    m = re.search(r"([\d.]+)\s*أو\s*أعلى", t)
    if m:
        return {"kind": "min", "value": float(m.group(1)), "raw": t}
    m = re.search(r"([\d.]+)\s*من\s*([\d.]+)", t)
    if m:
        return {"kind": "ratio", "value": float(m.group(1)) / float(m.group(2)), "raw": t}
    m = re.search(r"([\d.]+)\s*°", t)
    if m:
        return {"kind": "abs", "value": float(m.group(1)), "raw": t}
    m = re.search(r"([\d.]+)\s*نقاط", t)
    if m:
        return {"kind": "abs", "value": float(m.group(1)) / 100.0, "raw": t}
    return {"kind": "unknown", "raw": t}


def load_impl(check_id):
    path = os.path.join(IMPL_DIR, "impl_%s.py" % check_id.lower())
    if not os.path.exists(path):
        return None, path
    spec = importlib.util.spec_from_file_location("impl_" + check_id.lower(), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, path


def compare(measured, expected, tol):
    """يقارن قاموس قياس بقاموس معلوم. كل مفتاح يُحكم وحده، والحكم يُقال."""
    rows = []
    ok = True
    for key, exp in expected.items():
        got = measured.get(key)
        if got is None:
            rows.append({"metric": key, "expected": exp, "measured": None, "pass": False,
                         "why": "لم يُقس"})
            ok = False
            continue
        kind = tol.get("kind", "unknown")
        if kind == "abs":
            delta = abs(float(got) - float(exp))
            good = delta <= tol["value"]
        elif kind == "rel":
            delta = abs(float(got) - float(exp)) / abs(float(exp)) if exp else abs(float(got))
            good = delta <= tol["value"]
        elif kind == "min":
            delta = float(got) - float(exp)
            good = float(got) >= tol["value"]
        elif kind == "ratio":
            delta = float(got) - float(exp)
            good = float(got) >= tol["value"]
        else:
            delta = None
            good = False
        ok = ok and good
        rows.append({"metric": key, "expected": exp, "measured": got,
                     "delta": None if delta is None else round(delta, 6),
                     "tolerance": tol.get("raw"), "pass": bool(good)})
    return ok, rows


def run_one(spec, args):
    cid = spec["id"]
    mod, path = load_impl(cid)
    base = {"id": cid, "place_en": spec.get("place_en", ""), "answer_en": spec.get("answer_en", ""),
            "source": spec.get("source", ""), "tolerance": spec.get("tolerance", ""),
            "spec_file": "docs/checks.json"}
    if mod is None:
        return dict(base, status="unimplemented",
                    why="لا تنفيذ بعد: %s غير موجود" % os.path.relpath(path, ROOT))
    if not hasattr(mod, "run"):
        return dict(base, status="unimplemented", why="الملف موجود بلا دالة run()")
    t0 = time.time()
    try:
        out = mod.run(args)
    except Exception as e:  # التنفيذ قد يحتاج شبكة أو ملفًا: يُقال ولا يُبلع
        return dict(base, status="error", why="%s: %s" % (type(e).__name__, str(e)[:300]),
                    elapsed_s=round(time.time() - t0, 2))
    expected = out.get("expected") or {}
    measured = out.get("measured") or {}
    tol = parse_tolerance(out.get("tolerance") or spec.get("tolerance"))
    if tol.get("kind") == "unknown" and out.get("tolerance_kind"):
        tol = {"kind": out["tolerance_kind"], "value": out.get("tolerance_value"), "raw": spec.get("tolerance")}
    ok, rows = compare(measured, expected, tol)
    fixtures = {}
    for f in out.get("fixtures", []):
        p = f if os.path.isabs(f) else os.path.join(ROOT, f)
        fixtures[os.path.relpath(p, ROOT)] = sha(p) if os.path.exists(p) else "missing"
    return dict(base, status="pass" if ok else "fail", ok=ok, metrics=rows,
                tolerance_parsed=tol, fixtures=fixtures,
                code={"harness": sha(os.path.abspath(__file__)), "impl": sha(path)},
                evidence=out.get("evidence", {}),
                elapsed_s=round(time.time() - t0, 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="B1,B2 أو فحص واحد")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    specs = json.load(open(SPECS, encoding="utf-8"))["checks"]
    wanted = [s.strip().upper() for s in args.only.split(",") if s.strip()]
    if wanted:
        specs = [s for s in specs if s["id"].upper() in wanted]

    if args.list:
        for s in specs:
            mod, _ = load_impl(s["id"])
            print("%-4s %-52s %s" % (s["id"], s["place_en"][:52],
                                     "منفَّذ" if mod else "—"))
        return 0

    results = [run_one(s, args) for s in specs]
    fp = {"product": product_version(),
          "data": {r["id"]: r.get("fixtures", {}) for r in results if r.get("fixtures")},
          "code": {r["id"]: r.get("code", {}) for r in results if r.get("code")},
          "harness": sha(os.path.abspath(__file__)),
          "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    doc = {"version": 1, "fingerprint": fp, "results": results}
    if not wanted:
        json.dump(doc, open(RESULTS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if args.json:
        print(json.dumps(doc, ensure_ascii=False, indent=1))
    else:
        for r in results:
            print("%-4s %-10s %s" % (r["id"], r["status"], r.get("why", "")))
            for m in r.get("metrics", []):
                print("      %-18s measured=%-14s expected=%-14s %s" %
                      (m["metric"], m["measured"], m["expected"], "✓" if m["pass"] else "✗"))
        counts = {}
        for r in results:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        print("—", ", ".join("%s=%d" % kv for kv in sorted(counts.items())),
              "| product:", fp["product"].get("commit", fp["product"].get("kind")))
        if not wanted:
            print("— wrote", os.path.relpath(RESULTS, ROOT))
    return 0 if all(r["status"] in ("pass", "unimplemented") for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
