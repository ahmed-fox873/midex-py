#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تصدير ورقة بلا اعتماد على Overpass: يرفع ملف معالم (GeoJSON) ثم يُصدّر الورقة
من بيانات الملف نفسه. للتحقق من التخطيط حين تكون المرايا معطّلة.
    python3 export-upload.py <url> <out.png> <geojson> [request]
"""
import base64, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp

PORT = int(os.environ.get("CDP_PORT", "9222"))
cdp.PORT = PORT


def main():
    url, out, gj = sys.argv[1], sys.argv[2], sys.argv[3]
    req = sys.argv[4] if len(sys.argv) > 4 else "مساجد المعادي"
    tabs = cdp.http("/json/list")
    page = next(t for t in tabs if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 2, "mobile": True})
    ws.call("Page.navigate", {"url": url})
    time.sleep(7)
    lay = os.environ.get("LAYOUT_JSON")
    if lay:
        ws.call("Runtime.evaluate", {"expression": "localStorage.setItem('mx-layout', %s)" % json.dumps(lay)})
        ws.call("Page.navigate", {"url": url})
        time.sleep(7)

    # ابدأ الطلب؛ لا يهم إن فشل جلب OSM: نكمل بملف المعالم
    js = r"""
    (async () => {
      const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
      document.getElementById("ask").value=%s;
      document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
      const el=document.getElementById("result"), st=document.getElementById("state");
      for(let i=0;i<12;i++){ await sleep(1000);
        if((!el.hidden && document.getElementById("dsum").textContent) || !st.hidden) break; }
      return JSON.stringify({result:!el.hidden, state:!st.hidden,
        stateTitle:(document.getElementById("stateTitle")||{}).textContent||""});
    })()
    """ % json.dumps(req, ensure_ascii=False)
    r = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True})
    print("STEP1", r.get("result", {}).get("result", {}).get("value"))

    # ارفع الملف عبر حقل الملف
    ws.call("DOM.enable")
    doc = ws.call("DOM.getDocument", {"depth": -1})
    root = doc["result"]["root"]["nodeId"]
    q = ws.call("DOM.querySelector", {"nodeId": root, "selector": "#file"})
    node = q["result"]["nodeId"]
    ws.call("DOM.setFileInputFiles", {"files": [gj], "nodeId": node})
    time.sleep(3)
    js2 = r"""
    (async () => {
      const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
      document.getElementById("file").dispatchEvent(new Event("change",{bubbles:true}));
      const el=document.getElementById("result");
      for(let i=0;i<25;i++){ await sleep(1000); if(!el.hidden && document.getElementById("dsum").textContent) break; }
      return JSON.stringify({result:!el.hidden, dsum:(document.getElementById("dsum")||{}).textContent||"",
        up:(document.getElementById("uploadInfo")||{}).textContent||""});
    })()
    """
    r2 = ws.call("Runtime.evaluate", {"expression": js2, "awaitPromise": True, "returnByValue": True})
    print("STEP2", r2.get("result", {}).get("result", {}).get("value"))

    # صدّر الورقة
    js3 = r"""
    (async () => {
      const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
      window.__grab=null;
      const orig=HTMLAnchorElement.prototype.click;
      HTMLAnchorElement.prototype.click=function(){ try{ if(this.href) window.__grab=this.href; }catch(e){} };
      document.getElementById("pngBtn").click();
      for(let i=0;i<120;i++){ await sleep(1000); if(window.__grab) break; }
      HTMLAnchorElement.prototype.click=orig;
      if(!window.__grab) return JSON.stringify({err:"no link"});
      let b64=null;
      if(window.__grab.startsWith("data:")) b64=window.__grab.split(",")[1];
      else { const rr=await fetch(window.__grab); const bl=await rr.blob();
        b64=await new Promise((res)=>{ const fr=new FileReader(); fr.onload=()=>res(String(fr.result).split(",")[1]); fr.readAsDataURL(bl); }); }
      return JSON.stringify({ok:true})+"\n"+b64;
    })()
    """
    r3 = ws.call("Runtime.evaluate", {"expression": js3, "awaitPromise": True, "returnByValue": True})
    val = r3.get("result", {}).get("result", {}).get("value") or ""
    head, _, b64 = val.partition("\n")
    print("STEP3", head)
    if b64:
        open(out, "wb").write(base64.b64decode(b64))
        print(json.dumps({"file": out, "bytes": os.path.getsize(out)}))


main()
