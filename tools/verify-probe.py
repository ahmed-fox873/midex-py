#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يقرأ سطر التحقق كما يظهر فعلًا: صنفه، وما لا يفحصه، والطريقتان.
    python3 verify-probe.py <url> <request> [png]"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp
cdp.PORT = int(os.environ.get("CDP_PORT", "9222"))
MOCK = {"version": 0.6, "generator": "mock", "osm3s": {"timestamp_osm_base": "2026-12-23T19:00:00Z", "copyright": "mock"}, "elements": []}
for i in range(20):
    lat = 29.9540 + (i % 5) * 0.0032; lon = 31.2450 + (i // 5) * 0.0045
    MOCK["elements"].append({"type": "node", "id": 1000 + i, "lat": round(lat, 5), "lon": round(lon, 5),
        "tags": {"amenity": "place_of_worship", "religion": "muslim", "name": "Mosque %d" % i, "name:ar": "مسجد %d" % i}})
INJECT = ("window.__mockOverpass = %s;\n(() => { const of = window.fetch;\n  window.fetch = function(u, o) {\n"
          "    const s = String((u && u.url) || u);\n    if (/overpass|api\\.openstreetmap\\.org/.test(s)) {\n"
          "      return Promise.resolve(new Response(JSON.stringify(window.__mockOverpass), { status: 200, headers: { 'Content-Type': 'application/json' } }));\n"
          "    }\n    return of.apply(window, arguments);\n  };\n})();\n") % json.dumps(MOCK)
url, req = sys.argv[1], sys.argv[2]
png = sys.argv[3] if len(sys.argv) > 3 else None
tabs = cdp.http("/json/list"); page = next(t for t in tabs if t.get("type") == "page")
ws = cdp.WS(page["webSocketDebuggerUrl"])
ws.call("Emulation.setDeviceMetricsOverride", {"width": 344, "height": 740, "deviceScaleFactor": 2, "mobile": True})
ws.call("Page.enable"); ws.call("Runtime.enable")
ws.call("Page.addScriptToEvaluateOnNewDocument", {"source": INJECT})
ws.call("Page.navigate", {"url": url}); time.sleep(6)
js = r"""
(async () => { const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  document.getElementById("ask").value=%s;
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  const el=document.getElementById("result"), st=document.getElementById("state");
  for(let i=0;i<45;i++){ await sleep(1000); if((!el.hidden && document.getElementById("dsum").textContent) || !st.hidden) break; }
  const v=document.getElementById("verify");
  return JSON.stringify({result:!el.hidden, verify:(v?v.innerText:"").replace(/\n+/g," | "),
    figs:[...document.querySelectorAll("#dsum .f, #dsum b")].slice(0,6).map(x=>x.innerText),
    state:((document.getElementById("stateBody")||{}).textContent||"").slice(0,160)});
})()""" % json.dumps(req, ensure_ascii=False)
r = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True})
print("RUN", r.get("result", {}).get("result", {}).get("value"))
if png:
    import base64
    ws.call("Runtime.evaluate", {"expression": "window.scrollTo(0, document.getElementById('verify').getBoundingClientRect().top + window.scrollY - 60)"})
    time.sleep(1)
    shot = ws.call("Page.captureScreenshot", {"format": "png"})
    open(png, "wb").write(base64.b64decode(shot["result"]["data"]))
    print("PNG", png)
