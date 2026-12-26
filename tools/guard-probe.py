#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يختبر حارس القراءة على الصفحة نفسها: قراءة ناجحة (يُطبع اسم المرآة وعمر اللقطة)،
ثم تُعاد كتابة الذاكرة بلقطة عمرها ٣ أيام وتُحجب المرايا، فتُرفض الورقة كلها.
    python3 guard-probe.py <url>
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp

PORT = int(os.environ.get("CDP_PORT", "9222"))
cdp.PORT = PORT

RUN = r"""
(async (req) => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  document.getElementById("ask").value=req;
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  const el=document.getElementById("result"), st=document.getElementById("state");
  for(let i=0;i<110;i++){ await sleep(1000);
    if((!el.hidden && document.getElementById("dsum").textContent) || !st.hidden) break; }
  const out={};
  out.resultShown=!el.hidden;
  out.stateShown=!st.hidden;
  if(out.resultShown){
    out.rmeta=document.getElementById("rmeta").textContent;
    out.figures=Array.from(document.querySelectorAll("#figures .fig")).map(n=>n.textContent);
    out.dsum=document.getElementById("dsum").textContent;
  }
  if(out.stateShown){
    out.stateTitle=document.getElementById("stateTitle").textContent;
    out.stateBody=document.getElementById("stateBody").textContent;
  }
  return JSON.stringify(out);
})(%s)
"""


def main():
    url = sys.argv[1]
    tabs = cdp.http("/json/list")
    page = next(t for t in tabs if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 2, "mobile": True})
    ws.call("Page.navigate", {"url": url})
    time.sleep(7)
    req = json.dumps("مساجد المعادي", ensure_ascii=False)
    r1 = ws.call("Runtime.evaluate", {"expression": RUN % req, "awaitPromise": True, "returnByValue": True})
    print("RUN1", r1.get("result", {}).get("result", {}).get("value"))

    # الذاكرة تُعاد كتابتها بلقطة عمرها ٣ أيام
    age = ws.call("Runtime.evaluate", {"expression": r"""
      (() => {
        const old = Date.now() - 3*24*3600*1000;
        const keys = Object.keys(localStorage).filter(k=>k.startsWith("mx-cache:"));
        let n=0;
        keys.forEach(k=>{ try{ const o=JSON.parse(localStorage.getItem(k));
          o.at=old; o.epoch=Math.floor(old/1000); o.snapshot=new Date(old).toISOString();
          localStorage.setItem(k, JSON.stringify(o)); n++; }catch(e){} });
        return JSON.stringify({rewritten:n, keys:keys.length});
      })()
    """, "returnByValue": True})
    print("CACHE", age.get("result", {}).get("result", {}).get("value"))

    ws.call("Network.enable")
    ws.call("Network.setBlockedURLs", {"urls": ["*overpass*", "*api.openstreetmap.org*", "*nominatim*"]})
    r2 = ws.call("Runtime.evaluate", {"expression": RUN % req, "awaitPromise": True, "returnByValue": True})
    print("RUN2", r2.get("result", {}).get("result", {}).get("value"))


main()
