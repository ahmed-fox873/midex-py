#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ينزّل ورقة A4 الحقيقية (300 نقطة/بوصة) من الصفحة الحيّة: يعترض رابط التنزيل
الذي يبنيه الزر ويأخذ بايتاته، فلا يعتمد على مجلد تنزيل المتصفح.
    python3 export-sheet2.py <url> <out.png> [request]
"""
import base64, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp

PORT = int(os.environ.get("CDP_PORT", "9222"))
cdp.PORT = PORT


def main():
    url, out = sys.argv[1], sys.argv[2]
    req = sys.argv[3] if len(sys.argv) > 3 else "مساجد المعادي"
    tabs = cdp.http("/json/list")
    page = next(t for t in tabs if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 2, "mobile": True})
    ws.call("Page.navigate", {"url": url})
    time.sleep(8)
    lay = os.environ.get("LAYOUT_JSON")
    if lay:
        ws.call("Runtime.evaluate", {"expression": "localStorage.setItem('mx-layout', %s)" % json.dumps(lay)})
        ws.call("Page.navigate", {"url": url})
        time.sleep(8)
    js = r"""
    (async () => {
      const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
      const out={build:(document.getElementById("build")||{}).textContent||""};
      document.getElementById("ask").value=%s;
      document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
      const el=document.getElementById("result");
      for(let i=0;i<110;i++){ await sleep(1000); if(!el.hidden && document.getElementById("dsum").textContent) break; }
      out.ran=!el.hidden;
      if(!out.ran){ const st=document.getElementById("state");
        out.stateText=st&&!st.hidden?(document.getElementById("stateTitle").textContent+" | "+document.getElementById("stateBody").textContent).slice(0,300):""; return JSON.stringify(out); }
      out.dsum=document.getElementById("dsum").textContent;
      window.__grab=null;
      const orig=HTMLAnchorElement.prototype.click;
      HTMLAnchorElement.prototype.click=function(){ try{ if(this.href) window.__grab=this.href; }catch(e){} };
      document.getElementById("pngBtn").click();
      for(let i=0;i<120;i++){ await sleep(1000); if(window.__grab) break; }
      HTMLAnchorElement.prototype.click=orig;
      if(!window.__grab) { out.err="no download link"; return JSON.stringify(out); }
      out.kind=window.__grab.slice(0,5);
      let b64=null;
      if(window.__grab.startsWith("data:")) b64=window.__grab.split(",")[1];
      else { const r=await fetch(window.__grab); const bl=await r.blob();
        b64=await new Promise((res)=>{ const fr=new FileReader(); fr.onload=()=>res(String(fr.result).split(",")[1]); fr.readAsDataURL(bl); }); }
      out.b64len=b64.length;
      out.head=b64.slice(0,12);
      return JSON.stringify(out)+"\n"+b64;
    })()
    """ % json.dumps(req, ensure_ascii=False)
    res = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True})
    val = res.get("result", {}).get("result", {}).get("value") or ""
    head, _, b64 = val.partition("\n")
    print(head)
    if b64:
        data = base64.b64decode(b64)
        open(out, "wb").write(data)
        print(json.dumps({"file": out, "bytes": len(data)}))
        try:
            from PIL import Image
            im = Image.open(out)
            print(json.dumps({"size": im.size, "mode": im.mode}))
        except Exception as e:
            print("PIL:", e)


main()
