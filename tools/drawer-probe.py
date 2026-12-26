#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يقيس ما يظهر في الدرج عند ارتفاع معيّن: هل بطاقات الأرقام وصف التصدير داخل الحدّ
بدون سحب، وعلى أي ارتفاع يظهر آخر زر. يقيس على عرض 344 حقيقي.
    python3 drawer-probe.py <url> <out.png> [height]
"""
import base64, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp

PORT = int(os.environ.get("CDP_PORT", "9222"))
cdp.PORT = PORT
W = int(os.environ.get("PROBE_W", "344"))
H = int(os.environ.get("PROBE_H", "611"))


def main():
    url, out = sys.argv[1], sys.argv[2]
    tabs = cdp.http("/json/list")
    page = next(t for t in tabs if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Emulation.setDeviceMetricsOverride",
            {"width": W, "height": H, "deviceScaleFactor": 2, "mobile": True})
    ws.call("Page.navigate", {"url": url})
    time.sleep(8)
    js = r"""
    (async () => {
      const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
      const out={innerWidth:innerWidth, innerHeight:innerHeight};
      document.getElementById("ask").value="مساجد المعادي";
      document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
      for(let i=0;i<110;i++){ await sleep(1000);
        const r=document.getElementById("result");
        if(r && !r.hidden && document.getElementById("dsum").textContent) break; }
      const el=document.getElementById("result");
      out.ran = !!el && !el.hidden;
      if(!out.ran){ const st=document.getElementById("state"); out.stateShown = !!st && !st.hidden; out.stateText = st ? (document.getElementById("stateTitle").textContent+" | "+document.getElementById("stateBody").textContent).slice(0,400) : ""; return JSON.stringify(out); }
      out.stateAfterRun = el.dataset.state;
      out.drawerHAfterRun = Math.round(el.getBoundingClientRect().height);
      const body=document.getElementById("dbody");
      const bt=body.getBoundingClientRect().top;
      const rel=(sel)=>{const n=document.querySelector(sel); if(!n) return null;
        const b=n.getBoundingClientRect(); return {top:Math.round(b.top-bt), bottom:Math.round(b.bottom-bt), h:Math.round(b.height)};};
      out.content={
        figures: rel("#figures"), verify: rel("#verify"), arealine: rel("#arealine"),
        provenance: rel("#provenance"), dlbar: rel(".dlbar"),
        scrollH: Math.round(body.scrollHeight)
      };
      const handle=document.getElementById("handle");
      out.handleH = Math.round(handle.getBoundingClientRect().height);
      // أعلى ارتفاع يلزم ليظهر آخر زر تصدير بلا سحب
      const need = out.content.dlbar ? out.content.dlbar.bottom + out.handleH : null;
      out.needPx = need;
      out.needVh = need ? +(100*need/innerHeight).toFixed(1) : null;
      out.fit={};
      for(const vh of [25,40,50,56,60,62,68,76]){
        el.style.height=vh+"vh"; await sleep(250);
        const dh=el.getBoundingClientRect().height;
        const db=body.getBoundingClientRect();
        const dl=document.querySelector(".dlbar").getBoundingClientRect();
        out.fit[vh]={drawer:Math.round(dh), body:Math.round(db.height),
                     dlbarVisible: dl.bottom <= db.bottom+1 && dl.top >= db.top-1,
                     figuresVisible: document.querySelector("#figures").getBoundingClientRect().bottom <= db.bottom+1};
      }
      el.style.height="";
      el.dataset.state="third"; await sleep(300);
      return JSON.stringify(out);
    })()
    """
    res = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True})
    print(res.get("result", {}).get("result", {}).get("value"))
    shot = ws.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
    data = base64.b64decode(shot["result"]["data"])
    open(out, "wb").write(data)
    print(json.dumps({"png": out, "bytes": len(data)}))


main()
