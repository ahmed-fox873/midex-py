#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تشخيص التصدير: يشغّل طلبًا (بملف معالم إن لزم)، يضغط زر PNG، ويطبع نص الزر
وأي استثناء في الصفحة — لمعرفة سبب عدم نزول الورقة.
    python3 export-diag.py <url> <geojson>
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp

PORT = int(os.environ.get("CDP_PORT", "9222"))
cdp.PORT = PORT


def main():
    url, gj = sys.argv[1], sys.argv[2]
    tabs = cdp.http("/json/list")
    page = next(t for t in tabs if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 2, "mobile": True})
    ws.call("Page.navigate", {"url": url})
    time.sleep(6)
    ws.call("Runtime.evaluate", {"expression": "window.__errs=[]; window.addEventListener('error',e=>window.__errs.push(String(e.message||e.error))); window.addEventListener('unhandledrejection',e=>window.__errs.push('rej '+String(e.reason&&e.reason.message||e.reason)));"})
    ws.call("Runtime.evaluate", {"expression": "document.getElementById('ask').value='مساجد المعادي'; document.getElementById('askform').dispatchEvent(new Event('submit',{cancelable:true,bubbles:true}));"})
    time.sleep(12)
    ws.call("DOM.enable")
    doc = ws.call("DOM.getDocument", {"depth": -1})
    node = ws.call("DOM.querySelector", {"nodeId": doc["result"]["root"]["nodeId"], "selector": "#file"})["result"]["nodeId"]
    ws.call("DOM.setFileInputFiles", {"files": [gj], "nodeId": node})
    time.sleep(2)
    r = ws.call("Runtime.evaluate", {"expression": """
    (async () => {
      const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
      document.getElementById("file").dispatchEvent(new Event("change",{bubbles:true}));
      const el=document.getElementById("result");
      for(let i=0;i<25;i++){ await sleep(1000); if(!el.hidden && document.getElementById("dsum").textContent) break; }
      return JSON.stringify({result:!el.hidden, dsum:(document.getElementById("dsum")||{}).textContent||""});
    })()""", "awaitPromise": True, "returnByValue": True})
    print("RUN", r.get("result", {}).get("result", {}).get("value"))
    ws.call("Runtime.evaluate", {"expression": "document.getElementById('pngBtn').click()"})
    for i in range(9):
        time.sleep(5)
        s = ws.call("Runtime.evaluate", {"expression": "JSON.stringify({btn:(document.getElementById('pngBtn')||{}).textContent||'', errs:(window.__errs||[]).slice(0,4)})", "returnByValue": True})
        print(i, s.get("result", {}).get("result", {}).get("value"))


main()
