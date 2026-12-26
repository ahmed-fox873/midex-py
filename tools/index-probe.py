#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يختبر مسار المؤشر على الصفحة بعامل مُحاكى: صورة وأرقام، ثم رفض عند تغطية منخفضة.
    python3 index-probe.py <url>
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp

PORT = int(os.environ.get("CDP_PORT", "9222"))
cdp.PORT = PORT

PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg=="

INJECT = """
window.__wk = { calls: [], coverage: 0.86 };
(() => {
  const of = window.fetch;
  window.fetch = function(u, o) {
    const s = String((u && u.url) || u);
    if (s.indexOf("nominatim") >= 0 || s.indexOf("geocode") >= 0) {
      return Promise.resolve(new Response(JSON.stringify([{ lat: "30.0444", lon: "31.2357", display_name: "القاهرة، مصر",
        boundingbox: ["29.95", "30.13", "31.13", "31.35"], address: { country_code: "eg" } }]),
        { status: 200, headers: { "Content-Type": "application/json" } }));
    }
    if (s.indexOf("midex-cdse.test.workers.dev") >= 0) {
      window.__wk.calls.push(s);
      if (s.indexOf("/v1/ndvi-stats") >= 0) {
        return Promise.resolve(new Response(JSON.stringify({ mean: 0.28, min: -0.4, max: 0.82, stdev: 0.13,
          percentiles: { "50.0": 0.26 }, validPixels: 120000, noDataPixels: 19000,
          coverage: window.__wk.coverage, pixelMetres: 992 }),
          { status: 200, headers: { "Content-Type": "application/json" } }));
      }
      const bin = Uint8Array.from(atob("%s"), (c) => c.charCodeAt(0));
      return Promise.resolve(new Response(bin, { status: 200, headers: { "Content-Type": "image/png", "x-pixel-metres": "992" } }));
    }
    return of.apply(window, arguments);
  };
})();
""" % PNG


def main():
    url = sys.argv[1]
    tabs = cdp.http("/json/list")
    page = next(t for t in tabs if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Page.enable")
    ws.call("Runtime.enable")
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 344, "height": 740, "deviceScaleFactor": 2, "mobile": True})
    ws.call("Page.addScriptToEvaluateOnNewDocument", {"source": INJECT})
    ws.call("Page.navigate", {"url": url})
    time.sleep(7)
    ws.call("Runtime.evaluate", {"expression": "localStorage.setItem('mx-cdse-worker','https://midex-cdse.test.workers.dev')"})

    js = r"""
    (async () => {
      const s=(ms)=>new Promise(r=>setTimeout(r,ms));
      document.getElementById("ask").value="NDVI القاهرة";
      document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
      for(let i=0;i<40;i++){ await s(500); if(!document.getElementById("question").hidden && document.getElementById("question").textContent.indexOf("NDVI")>=0) break; }
      const q=document.getElementById("question");
      const steps=[...document.querySelectorAll("#steps li")].map(n=>n.textContent.trim());
      return JSON.stringify({calls:(window.__wk.calls||[]), q:q.textContent.slice(0,320), qhidden:q.hidden,
        steps:steps.slice(0,4), hasOverlay: !!(window.__hasOverlay)});
    })()
    """
    r = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True})
    print("GOOD", r.get("result", {}).get("result", {}).get("value"))

    # تغطية ٢٠٪ ← لا رقم
    ws.call("Runtime.evaluate", {"expression": "window.__wk.coverage = 0.2;"})
    js2 = r"""
    (async () => {
      const s=(ms)=>new Promise(r=>setTimeout(r,ms));
      document.getElementById("question").hidden = true;
      document.getElementById("ask").value="NDVI القاهرة";
      document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
      for(let i=0;i<40;i++){ await s(500); const st=document.getElementById("state"); if(!st.hidden) break; }
      const st=document.getElementById("state");
      return JSON.stringify({stateShown:!st.hidden, title:(document.getElementById("stateTitle")||{}).textContent||"",
        body:((document.getElementById("stateBody")||{}).textContent||"").slice(0,220)});
    })()
    """
    r2 = ws.call("Runtime.evaluate", {"expression": js2, "awaitPromise": True, "returnByValue": True})
    print("CLOUDY", r2.get("result", {}).get("result", {}).get("value"))


main()
