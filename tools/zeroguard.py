#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""حارس الغياب الكاذب: الصفحة تقول «لا يوجد» وOverpass يقول «هناك».

العيب الذي وُلد هذا الحارس من أجله: «٥٠٠ متر حول المدارس في المعادي» أعادت
«لا بيانات كافية — لا يوجد أي مدرسة داخل هذا المكان» وOverpass يعيد ١٢ مدرسة في
نفس الصندوق. السبب كان في توزيع الأدوار لا في البيانات، والرسالة نسبت الغياب
إلى المكان.

القاعدة: لكل سحب، إن قال الموقع صفرًا/«لا بيانات» وقال Overpass أكثر من صفر
لنفس الوسم ونفس الصندوق ⇒ فشل. الأماكن تُسحب عشوائيًا من عدة بلدان في كل تشغيل،
فلا يبقى الحارس على حالة واحدة.

    python3 tools/zeroguard.py --draws 6
    python3 tools/zeroguard.py --draws 6 --json docs/zeroguard.json
"""
import argparse
import json
import os
import random
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, "docs")
LIVE = "https://ahmed-fox873.github.io/midex-py/"
PORT = int(os.environ.get("CDP_PORT", "9489"))

# أماكن في مصر وخارجها: الحارس لا يبقى على حي واحد.
PLACES = [
    ("المعادي", "مصر", [31.245, 29.954, 31.265, 29.9697]),
    ("طنطا", "مصر", [30.97, 30.76, 31.03, 30.81]),
    ("أسوان", "مصر", [32.86, 24.06, 32.94, 24.12]),
    ("المنصورة", "مصر", [31.35, 31.02, 31.41, 31.06]),
    ("بورسعيد", "مصر", [32.28, 31.24, 32.33, 31.28]),
    ("أسيوط", "مصر", [31.15, 27.16, 31.21, 27.20]),
    ("الرياض", "السعودية", [46.65, 24.66, 46.76, 24.76]),
    ("عمّان", "الأردن", [35.87, 31.93, 35.97, 31.99]),
    ("الدار البيضاء", "المغرب", [-7.66, 33.55, -7.56, 33.61]),
    ("الخرطوم", "السودان", [32.49, 15.55, 32.57, 15.62]),
    ("إستانبول", "تركيا", [28.94, 41.00, 29.02, 41.06]),
]

# عائلات «حول/داخل» التي تعتمد على وجود معالم، بوسومها
FAMILIES = [
    ("buffer", "٥٠٠ متر حول {f} في {p}", {"amenity": "school"}),
    ("buffer", "٣٠٠ متر حول {f} في {p}", {"amenity": "pharmacy"}),
    ("buffer", "حول {f} ٤٠٠ متر في {p}", {"amenity": "place_of_worship"}),
    ("density", "كثافة {f} في {p}", {"amenity": "pharmacy"}),
    ("count_within", "عدد {f} داخل ١ كم من المدارس في {p}", {"amenity": "pharmacy"}),
]
FEATURE_WORD = {"school": "المدارس", "pharmacy": "الصيدليات", "place_of_worship": "المساجد"}


def overpass_count(bbox, tags, religion=None):
    """عدّ مستقل من Overpass لنفس الصندوق ونفس الوسم."""
    w, s, e, n = bbox
    box = "%s,%s,%s,%s" % (s, w, n, e)
    cond = "".join('["%s"="%s"]' % (k, v) for k, v in tags.items())
    if religion:
        cond += '["religion"="%s"]' % religion
    q = "[out:json][timeout:40];(" + "".join(
        t + cond + "(" + box + ");" for t in ("node", "way", "relation")) + ");out center tags;"
    body = urllib.parse.urlencode({"data": q}).encode()
    req = urllib.request.Request("https://overpass-api.de/api/interpreter", data=body,
                                 headers={"User-Agent": "midex-zeroguard/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.loads(r.read().decode("utf-8"))
        return len(d.get("elements", [])), None
    except Exception as exc:
        return None, str(exc)[:120]


RUN_JS = '''(async()=>{const s=ms=>new Promise(r=>setTimeout(r,ms));
 const a=document.getElementById("ask"); a.value=__Q__; a.dispatchEvent(new Event("input",{bubbles:true}));
 await s(300); document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
 for(let k=0;k<70;k++){await s(500); const st=document.getElementById("state"),r=document.getElementById("result");
   if(!st.hidden||!r.hidden)break;}
 await s(600);
 const S=window.MX.ui.state||{};
 const ok=!document.getElementById("result").hidden;
 const txt=ok?document.getElementById("figures").innerText:document.getElementById("state").innerText;
 return JSON.stringify({ok:ok, text:String(txt||"").replace(/\\s+/g," ").slice(0,120),
   subj:(S.layers&&S.layers.subject||[]).length, anch:(S.layers&&S.layers.anchor||[]).length});})()'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=6)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--json", default=os.path.join(DOCS, "zeroguard.json"))
    ap.add_argument("--url", default=LIVE)
    args = ap.parse_args()
    seed = args.seed if args.seed is not None else int(time.time()) % 100000
    rng = random.Random(seed)
    sys.path.insert(0, HERE)
    import cdp
    cdp.PORT = PORT
    page = next(t for t in cdp.http("/json/list") if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Page.enable"); ws.call("Runtime.enable"); ws.call("Network.enable")
    ws.call("Network.setCacheDisabled", {"cacheDisabled": True})
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 412, "height": 900, "deviceScaleFactor": 1, "mobile": True})

    draws = rng.sample([(p, f) for p in PLACES for f in FAMILIES], min(args.draws, len(PLACES) * len(FAMILIES)))
    rows, fails = [], []
    for (place, fam) in draws:
        name, country, bbox = place
        family, tmpl, tags = fam
        word = FEATURE_WORD.get(tags.get("amenity"), "المعالم")
        q = tmpl.format(f=word, p=name)
        ws.call("Page.navigate", {"url": args.url + ("?v=%d" % int(time.time() * 1000))})
        time.sleep(4.5)
        r = ws.call("Runtime.evaluate", {"expression": RUN_JS.replace("__Q__", json.dumps(q)),
                                         "awaitPromise": True, "returnByValue": True, "timeout": 120000})
        val = r.get("result", {}).get("result", {}).get("value")
        site = json.loads(val) if val else {"ok": False, "text": "no value", "subj": 0, "anch": 0}
        rel = tags.get("amenity") == "place_of_worship"
        op, err = overpass_count(bbox, tags, "muslim" if rel else None)
        # «تعذّر» ليست «لا يوجد»: الموقع حين يعجز عن الجلب يقول ذلك صراحةً، ولا
        # يُحسب ذلك غيابًا كاذبًا. الحارس يحاسب الادّعاء لا العجز.
        fetch_failed = (not site["ok"]) and (("تعذّر" in site["text"]) or ("الخدمة" in site["text"]) or ("أعد المحاولة" in site["text"]))
        says_none = ("لا يوجد" in site["text"]) or ("لا بيانات" in site["text"]) or ((not site["ok"]) and not fetch_failed)
        bad = says_none and (op or 0) > 0
        if fetch_failed:
            verdict = "fetch"
        else:
            verdict = "fail" if bad else "pass"
        rows.append({"request": q, "place": name, "country": country, "family": family,
                     "site_ok": site["ok"], "site_text": site["text"],
                     "site_subject": site["subj"], "site_anchor": site["anch"],
                     "overpass": op, "overpass_error": err,
                     "verdict": verdict})
        if bad:
            fails.append(rows[-1])
        print("%-5s %-22s %-10s site=%-5s subj=%-4d overpass=%s" % (
            verdict.upper(), q[:22], name, site["ok"], site["subj"], op))

    doc = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "url": args.url, "seed": seed,
           "draws": len(rows), "fail": len(fails), "rows": rows}
    if args.json:
        os.makedirs(os.path.dirname(args.json), exist_ok=True)
        json.dump(doc, open(args.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n%d سحبًا · %d فاشل · seed %d" % (len(rows), len(fails), seed))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
