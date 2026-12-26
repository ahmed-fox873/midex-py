#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يقيس الصفحة على عرض 344 نقطة CSS حقيقيًا عبر Emulation.setDeviceMetricsOverride،
ويطبع عرض اللوحات وحجم الخط، ويحفظ لقطة بالمقاس نفسه."""
import base64, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp

PORT = int(os.environ.get("CDP_PORT", "9222"))
cdp.PORT = PORT

def main():
    url = sys.argv[1]
    out = sys.argv[2]
    tabs = cdp.http("/json/list")
    page = next(t for t in tabs if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 344, "height": 740, "deviceScaleFactor": 2, "mobile": True})
    ws.call("Page.navigate", {"url": url})
    time.sleep(8)
    js = r"""
    (async () => {
      const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
      const r=(el)=>{ if(!el) return null; const b=el.getBoundingClientRect(); return {w:Math.round(b.width),h:Math.round(b.height),left:Math.round(b.left),font:getComputedStyle(el).fontSize}; };
      const out={innerWidth:innerWidth, innerHeight:innerHeight, dpr:devicePixelRatio};
      out.start=r(document.getElementById("start"));
      out.ask=r(document.getElementById("ask"));
      document.getElementById("ask").value="مساجد المعادي";
      document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
      for(let i=0;i<45;i++){ await sleep(1000); if(!document.getElementById("result").hidden||!document.getElementById("state").hidden) break; }
      out.ran=!document.getElementById("result").hidden;
      if(out.ran){
        document.getElementById("result").dataset.state="third"; await sleep(300);
        out.drawer=r(document.getElementById("result"));
        out.rq=r(document.getElementById("rq"));
        out.rqText=(document.getElementById("rq")||{}).textContent||"";
        out.dsum=(document.getElementById("dsum")||{}).textContent||"";
        const p=document.querySelector("#figures div, #figures p");
        out.figFont=p?getComputedStyle(p).fontSize:null;
      }
      return JSON.stringify(out);
    })()
    """
    res = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True})
    val = res.get("result", {}).get("result", {}).get("value")
    print(val)
    shot = ws.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
    data = base64.b64decode(shot["result"]["data"])
    open(out, "wb").write(data)
    print(json.dumps({"png": out, "bytes": len(data)}))

main()
