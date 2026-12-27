import json, sys, time
sys.path.insert(0, "/workspace/midex/tools")
import cdp
cdp.PORT = 9489

BASE = sys.argv[1] if len(sys.argv) > 1 else "https://ahmed-fox873.github.io/midex-py/"
# الحالات الأربع التي كشفت العيب: تُشغَّل في بوابة النشر.
QUICK = ["الدار البيضاء", "الإسكندرية", "الكويت", "دبي"]
CASES = [
    ("كثافة الصيدليات في الدار البيضاء", "المغرب"),
    ("كثافة الصيدليات في الإسكندرية", "مصر"),
    ("كثافة الصيدليات في طرابلس", "ليبيا"),
    ("كثافة الصيدليات في صنعاء", "اليمن"),
    ("كثافة الصيدليات في الكويت", "الكويت"),
    ("كثافة الصيدليات في دبي", "الإمارات"),
    ("كثافة الصيدليات في عمّان", "الأردن"),
    ("كثافة الصيدليات في مسقط", "عُمان"),
    ("كثافة الصيدليات في بيروت", "لبنان"),
]
want = sys.argv[2] if len(sys.argv) > 2 else ""
if want == "--quick":
    CASES = [c for c in CASES if any(k in c[0] for k in QUICK)]
if want and want != "--quick":
    CASES = [c for c in CASES if want in c[0]]

page = next(t for t in cdp.http("/json/list") if t.get("type") == "page")
ws = cdp.WS(page["webSocketDebuggerUrl"])
ws.call("Page.enable"); ws.call("Runtime.enable")
ws.call("Emulation.setDeviceMetricsOverride", {"width": 412, "height": 900, "deviceScaleFactor": 1, "mobile": True})

RUN = '''(async()=>{const s=ms=>new Promise(r=>setTimeout(r,ms));
 window.__placeTrace=[];
 const a=document.getElementById("ask"); a.value=__Q__; a.dispatchEvent(new Event("input",{bubbles:true}));
 await s(300); document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
 for(let k=0;k<70;k++){await s(500); const st=document.getElementById("state"),r=document.getElementById("result"),q=document.getElementById("question"); if(!st.hidden||!r.hidden||(!q.hidden&&q.innerText.trim()))break;}
 await s(600);
 const ok=!document.getElementById("result").hidden;
 const place=document.getElementById("decision").innerText.replace(/\\s+/g," ");
 const txt=(ok?document.getElementById("figures").innerText:document.getElementById("state").innerText+" "+document.getElementById("question").innerText).replace(/\\s+/g," ").slice(0,140);
 return JSON.stringify({ok:ok,place:place.slice(0,600),txt:txt});})()'''

bad = 0
for q, country in CASES:
    ws.call("Page.navigate", {"url": BASE + "?v=%d" % int(time.time() * 1000)})
    time.sleep(4)
    r = ws.call("Runtime.evaluate", {"expression": RUN.replace("__Q__", json.dumps(q)),
                                     "awaitPromise": True, "returnByValue": True, "timeout": 90000})
    v = r.get("result", {}).get("result", {}).get("value")
    d = json.loads(v) if v else {}
    place = d.get("place") or ""
    hit = country in place
    # قاعدة الامتداد: مساحة الكثافة يجب أن تكون وحدة استيطان. كثافة على دولة أو
    # محافظة أو دائرة نصف قطر تفشل.
    import re as _re
    m = _re.search(r"([0-9]+(?:\.[0-9]+)?)\s*كم²", place)
    km2 = float(m.group(1)) if m else None
    is_density = "كثافة" in q
    withheld = ("الكثافة محجوبة" in place) or ("لا كثافة هنا" in place)
    extent_bad = is_density and not withheld and km2 is not None and (km2 > 5000 or km2 < 1)
    circle_bad = is_density and not withheld and ("دائرة" in place)
    if not hit or extent_bad or circle_bad:
        bad += 1
    tag = "OK   " if (hit and not extent_bad and not circle_bad) else "WRONG"
    print(tag + "  " + q + "  →  expected " + country + ("" if hit else " · country mismatch") +
          (" · extent " + str(km2) + " km²" if extent_bad else "") + (" · circle" if circle_bad else ""))
    print("      " + (d.get("place") or "")[:150])
    print("      " + (d.get("txt") or "")[:120])
print("\n%d سؤالًا · %d في البلد المتوقع" % (len(CASES), len(CASES) - bad))
sys.exit(1 if bad else 0)
