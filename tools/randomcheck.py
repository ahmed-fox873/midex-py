#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص عشوائي على الصفحة الحقيقية: تحليل عشوائي × مكان عشوائي، بلا تكرار.

الغرض: رقم أمين عن نسبة الطلبات التي تفشل، لا مجموعة حالات مريحة نعرف أنها تنجح.
كل سحب يُسجَّل بما طُلب وما فعلته الصفحة وهل كان صحيحًا، والنتيجة تُكتب في
docs/random-check.json، والفاشلة تُضاف إلى docs/random-cases.json فتُعاد في كل
تشغيل بعد ذلك (مجموعة انحدار دائمة).

التشغيل:
    python3 tools/randomcheck.py                    # ١٢ سحبًا على الموقع الحيّ
    python3 tools/randomcheck.py --draws 24 --seed 7
    python3 tools/randomcheck.py --regression        # الحالات المحفوظة فقط
    python3 tools/randomcheck.py --local             # على بناء محلي بدل الموقع
"""
import argparse
import json
import os
import random
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, "docs")
LIVE = "https://ahmed-fox873.github.io/midex-py/"
PORT = int(os.environ.get("CDP_PORT", "9489"))

# ---------- سطح التحليل: ما تقوله الصفحة إنه يعمل، وما لا يعمل ----------
SUPPORTED = [
    ("density", "كثافة الصيدليات في {p}"),
    ("buffer", "٥٠٠ متر حول المدارس في {p}"),
    ("nearest", "أقرب مستشفى لكل صيدلية في {p}"),
    ("count_within", "عدد البنوك داخل ١ كم من المساجد في {p}"),
    ("coverage", "تغطية المدارس بالصيدليات في {p}"),
    ("matrix", "مصفوفة المسافات بين الصيدليات والمستشفيات في {p}"),
    ("grid", "شبكة ٥٠٠ متر للصيدليات في {p}"),
    ("kde", "كثافة نواة الصيدليات في {p}"),
    ("hotspot", "النقاط الساخنة للمدارس في {p}"),
    ("cluster", "تجميع الصيدليات في {p}"),
    ("hull", "المحيط المحدب للمدارس في {p}"),
    ("central", "المركز المتوسط للمدارس في {p}"),
    ("mediancentre", "الوسيط المكاني للمدارس في {p}"),
    ("ellipse", "القطع الناقص المعياري للمدارس في {p}"),
    ("nnindex", "مؤشر أقرب جار للمدارس في {p}"),
    ("direction", "اتجاه المدارس في {p}"),
]
UNSUPPORTED = [
    ("network", "تحليل شبكة الطرق في {p}"),
    ("watershed", "مستجمع مائي في {p}"),
    ("slope", "منحدرات من نموذج ارتفاع رقمي في {p}"),
    ("moran", "موران العالمي للمدارس في {p}"),
    ("lisa", "LISA للمدارس في {p}"),
    ("suitability", "ملاءمة مواقع للطاقة الشمسية في {p}"),
    ("classification", "تصنيف صورة {p}"),
    ("viewshed", "خط النظر من برج في {p}"),
    ("costdistance", "مسافة التكلفة من المدارس في {p}"),
    ("interpolation", "كريبنج للصيدليات في {p}"),
]
# مكان عادي: يجب أن يُحسب. مكان شاذ: لا يجوز أن يُعطى رقم بلا أساس.
PLACES = [
    ("المعادي", "normal"), ("الدقي", "normal"), ("المنصورة", "normal"),
    ("الإسكندرية", "normal"), ("أسيوط", "normal"), ("أسوان", "normal"),
    ("طنطا", "normal"), ("الزمالك", "normal"), ("بورسعيد", "normal"),
    ("البحر المتوسط", "sea"), ("منخفض القطارة", "desert"),
    ("حلايب", "border"), ("السلام", "ambiguous"), ("لندن", "abroad"),
]

# عبارات الصفحة التي تصنّف ما فعلته
ASK_FEATURE = ("أي معالم", "أي نوع", "أي معلم", "which features", "which kind")
ASK_ANALYSIS = ("أي تحليل", "which analysis")
ASK_PLACE = ("أي مكان", "أين", "which place")
REFUSE = ("لا يعمل", "لا يعمل هنا", "غير ممكن", "يحتاج", "لا يشغّل", "خارج نطاق", "تعذّر", "لا حدود", "لا بيانات")


def classify(out):
    """(kind, text) من نصّ الشاشة: result / asked_features / asked_place / refused / failed."""
    tag, _, text = out.partition("|")
    low = text
    if tag == "RESULT":
        return "result", low
    if tag == "STATE":
        return ("refused" if any(k in low for k in REFUSE) else "failed"), low
    if tag == "STATE":
        return ("refused" if any(k in low for k in REFUSE) else "failed"), low
    if any(k in low for k in ASK_ANALYSIS):
        return "asked_analysis", low
    if any(k in low for k in ASK_FEATURE):
        return "asked_features", low
    if any(k in low for k in ASK_PLACE):
        return "asked_place", low
    if any(k in low for k in REFUSE):
        return "refused", low
    return "message", low


def verdict(analysis_supported, place_kind, kind):
    """حكم على ما فعلته الصفحة. يُقرأ من النوع وحده، لا من ذوقي في اللحظة."""
    if kind == "result":
        if analysis_supported and place_kind == "normal":
            return True, "حُسب"
        if not analysis_supported:
            return False, "أعطى نتيجة لتحليل لا يشغّله"
        return False, "أعطى رقمًا لمكان لا يصحّ فيه"
    if not analysis_supported:
        if kind == "refused":
            return True, "رفض بالاسم"
        if kind == "asked_features":
            return False, "سأل «أي معالم» بدل تسمية التحليل"
        if kind == "asked_analysis":
            return False, "سأل «أي تحليل» بدل تسمية التحليل الذي طلبه"
        return False, "لم يسمِّ التحليل: " + kind
    if place_kind == "normal":
        return False, "لم يُحسب: " + kind
    return True, "رفض مشروع على مكان شاذ"


def draw(rng, analyses, places, used_a, used_p):
    """سحب بلا تكرار داخل التشغيل: تحليل ومكان لم يُستخدما."""
    a = [x for x in analyses if x[0] not in used_a]
    p = [x for x in places if x[0] not in used_p]
    if not a or not p:
        return None
    return rng.choice(a), rng.choice(p)


def open_page(url):
    sys.path.insert(0, HERE)
    import cdp
    cdp.PORT = PORT
    page = next(t for t in cdp.http("/json/list") if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Page.enable")
    ws.call("Runtime.enable")
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 1, "mobile": True})
    ws.call("Page.navigate", {"url": url + ("?v=%d" % int(time.time()))})
    time.sleep(7)
    return ws


RUN_JS = '''(async()=>{const s=(ms)=>new Promise(r=>setTimeout(r,ms));
 const nb=document.getElementById("newBtn"); if(nb && !nb.closest("[hidden]")){nb.click(); await s(400);}
 const a=document.getElementById("ask"); a.value=__Q__; a.dispatchEvent(new Event("input",{bubbles:true}));
 await s(400);
 document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
 for(let k=0;k<80;k++){await s(500); if(!document.getElementById("result").hidden||!document.getElementById("state").hidden||!document.getElementById("question").hidden)break;}
 await s(600);
 const r=document.getElementById("result"), st=document.getElementById("state"), q=document.getElementById("question");
 if(!st.hidden) return "STATE|"+st.innerText.replace(/\\s+/g," ").slice(0,140);
 if(!r.hidden) return "RESULT|"+r.innerText.replace(/\\s+/g," ").slice(0,140);
 if(!q.hidden && q.innerText.trim()) return "MESSAGE|"+q.innerText.replace(/\\s+/g," ").slice(0,180);
 return "STATE|"+st.innerText.replace(/\\s+/g," ").slice(0,140);})()'''


def reload(ws, url):
    ws.call("Page.navigate", {"url": url + ("?v=%d" % int(time.time() * 1000))})
    time.sleep(4.5)


def run_one(ws, request, tries=2):
    """قراءة الصفحة قد تعود فارغة إذا كان التبويب لا يزال يُحمّل: تُعاد مرة
    واحدة قبل أن تُسجَّل حالة، فلا يُقرأ بطء الشبكة كأنه فشل في المنتج."""
    js = RUN_JS.replace("__Q__", json.dumps(request))
    for k in range(tries):
        r = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True, "timeout": 120000})
        res = r.get("result", {})
        if res.get("exceptionDetails"):
            return "EXC|" + str(res["exceptionDetails"])[:150]
        val = res.get("result", {}).get("value")
        if val:
            return val
        time.sleep(2)
    return "EXC|no value"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=12)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--url", default=LIVE)
    ap.add_argument("--local", action="store_true", help="على خادم محلي على 8293 بدل الموقع")
    ap.add_argument("--regression", action="store_true", help="أعد الحالات المحفوظة فقط")
    args = ap.parse_args()
    seed = args.seed if args.seed is not None else int(time.time()) % 100000
    rng = random.Random(seed)
    url = "http://127.0.0.1:8293/" if args.local else args.url

    analyses = [("s:" + k, t, True) for k, t in SUPPORTED] + [("u:" + k, t, False) for k, t in UNSUPPORTED]
    places = [(n, kind) for n, kind in PLACES]

    cases = []
    reg_path = os.path.join(DOCS, "random-cases.json")
    saved = []
    if os.path.exists(reg_path):
        try:
            saved = json.load(open(reg_path, encoding="utf-8")).get("cases", [])
        except Exception:
            saved = []
    if args.regression:
        cases = [(c["analysis_id"], c["analysis"], c["supported"], c["place"], c["place_kind"], c["request"]) for c in saved]
    else:
        used_a, used_p = set(), set()
        for i in range(args.draws):
            d = draw(rng, analyses, places, used_a, used_p)
            if not d:
                break
            (aid, tmpl, sup), (pname, pkind) = d
            used_a.add(aid)
            used_p.add(pname)
            cases.append((aid, tmpl.replace("{p}", pname), sup, pname, pkind, tmpl.replace("{p}", pname)))
        # الحالات المحفوظة تُعاد في كل تشغيل: ما فشل مرة لا يعود صامتًا
        have = set(c[5] for c in cases)
        for c in saved:
            if c["request"] not in have:
                cases.append((c["analysis_id"], c["analysis"], c["supported"], c["place"], c["place_kind"], c["request"]))

    ws = open_page(url)
    build = run_build(ws)
    rows = []
    t0 = time.time()
    for n, (aid, analysis, sup, pname, pkind, request) in enumerate(cases, 1):
        reload(ws, url)
        out = run_one(ws, request)
        kind, text = classify(out)
        ok, why = verdict(sup, pkind, kind)
        rows.append({"n": n, "analysis_id": aid, "analysis": analysis, "supported": sup,
                     "place": pname, "place_kind": pkind, "request": request,
                     "outcome": kind, "verdict": "pass" if ok else "fail", "why": why,
                     "screen": text[:200]})
        print("%2d %-4s %-22s %-16s %s" % (n, "PASS" if ok else "FAIL", aid, pname, why))

    good = sum(1 for r in rows if r["verdict"] == "pass")
    bad = [r for r in rows if r["verdict"] == "fail"]
    doc = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "url": url, "build": build, "seed": seed,
           "seconds": round(time.time() - t0, 1), "draws": len(rows),
           "summary": {"pass": good, "fail": len(bad),
                       "by_outcome": {k: sum(1 for r in rows if r["outcome"] == k) for k in sorted(set(r["outcome"] for r in rows))}},
           "rows": rows}
    os.makedirs(DOCS, exist_ok=True)
    json.dump(doc, open(os.path.join(DOCS, "random-check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # مجموعة الانحدار: كل فاشل يبقى، ولا يُحذف ناجح بلا سبب
    keep = {c["request"]: c for c in saved}
    for r in bad:
        keep[r["request"]] = {"request": r["request"], "analysis_id": r["analysis_id"], "analysis": r["analysis"],
                              "supported": r["supported"], "place": r["place"], "place_kind": r["place_kind"],
                              "why": r["why"], "first_seen": time.strftime("%Y-%m-%d")}
    for r in rows:
        if r["verdict"] == "pass" and r["request"] in keep:
            keep[r["request"]]["fixed"] = time.strftime("%Y-%m-%d")
    json.dump({"updated": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "cases": list(keep.values())},
              open(reg_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n%d ناجح · %d فاشل · seed %d · %s" % (good, len(bad), seed, build))
    if bad:
        print("الفاشلة:")
        for r in bad:
            print("  " + r["request"] + "  ->  " + r["why"])
    print("كُتب: docs/random-check.json · docs/random-cases.json")


def run_build(ws):
    r = ws.call("Runtime.evaluate", {"expression": "window.MX_BUILD_STAMP + ' · ' + (window.MX_BUILD||'')",
                                     "returnByValue": True})
    return str(r.get("result", {}).get("result", {}).get("value"))


if __name__ == "__main__":
    main()
