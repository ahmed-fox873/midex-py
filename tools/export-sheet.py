#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ينزّل ورقة A4 الحقيقية (300 نقطة/بوصة) من الصفحة الحيّة عبر زر التنزيل،
لا لقطة شاشة. يطبع مسار الملف وحجمه وأبعاده.
    python3 export-sheet.py <url> <download-dir> [request]
"""
import base64, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp

PORT = int(os.environ.get("CDP_PORT", "9222"))
cdp.PORT = PORT


def main():
    url, dl = sys.argv[1], sys.argv[2]
    req = sys.argv[3] if len(sys.argv) > 3 else "مساجد المعادي"
    os.makedirs(dl, exist_ok=True)
    for f in os.listdir(dl):
        os.remove(os.path.join(dl, f))
    tabs = cdp.http("/json/list")
    page = next(t for t in tabs if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Browser.setDownloadBehavior", {"behavior": "allow", "downloadPath": dl, "eventsEnabled": True})
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 2, "mobile": True})
    ws.call("Page.navigate", {"url": url})
    time.sleep(8)
    js = r"""
    (async () => {
      const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
      const out={innerWidth:innerWidth, build:(document.getElementById("build")||{}).textContent||""};
      document.getElementById("ask").value=%s;
      document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
      const el=document.getElementById("result");
      for(let i=0;i<110;i++){ await sleep(1000); if(!el.hidden && document.getElementById("dsum").textContent) break; }
      out.ran=!el.hidden;
      if(!out.ran){ const st=document.getElementById("state");
        out.stateText=st&&!st.hidden?(document.getElementById("stateTitle").textContent+" | "+document.getElementById("stateBody").textContent).slice(0,300):""; return JSON.stringify(out); }
      out.dsum=document.getElementById("dsum").textContent;
      out.rmeta=document.getElementById("rmeta").textContent;
      out.arealine=document.getElementById("arealine").textContent;
      out.figures=Array.from(document.querySelectorAll("#figures .fig")).map(n=>n.textContent);
      out.decision=document.getElementById("decision").textContent.slice(0,300);
      document.getElementById("pngBtn").click();
      for(let i=0;i<90;i++){ await sleep(1000);
        const t=document.getElementById("pngBtn").textContent||"";
        if(/نزل|download/i.test(t) && /\d/.test(t)) { out.btnText=t; break; } }
      out.btnTextFinal=document.getElementById("pngBtn").textContent;
      return JSON.stringify(out);
    })()
    """ % json.dumps(req, ensure_ascii=False)
    res = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True})
    print(res.get("result", {}).get("result", {}).get("value"))
    time.sleep(6)
    files = [os.path.join(dl, f) for f in os.listdir(dl)]
    for f in files:
        print(json.dumps({"file": f, "bytes": os.path.getsize(f)}))
    try:
        from PIL import Image
        for f in files:
            if f.lower().endswith(".png"):
                im = Image.open(f)
                print(json.dumps({"png": f, "size": im.size, "mode": im.mode}))
    except Exception as e:
        print("PIL:", e)


main()
