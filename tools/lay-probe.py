#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يختبر محرّر التخطيط على 344: عدد المستطيلات، سحب العنوان، قياس المفتاح،
إخفاء الأرقام، وكتابة عنوان جديد. يطبع التخطيط المحفوظ.
    python3 lay-probe.py <url> <out.png>
"""
import base64, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp

PORT = int(os.environ.get("CDP_PORT", "9222"))
cdp.PORT = PORT


def main():
    url, out = sys.argv[1], sys.argv[2]
    tabs = cdp.http("/json/list")
    page = next(t for t in tabs if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 344, "height": 740, "deviceScaleFactor": 2, "mobile": True})
    ws.call("Page.navigate", {"url": url})
    time.sleep(7)
    js = r"""
    (async () => {
      const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
      const out={innerWidth:innerWidth, innerHeight:innerHeight};
      try { localStorage.removeItem("mx-layout"); } catch(e){}
      document.getElementById("ask").value="مساجد المعادي";
      document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
      const el=document.getElementById("result");
      for(let i=0;i<110;i++){ await sleep(1000); if(!el.hidden && document.getElementById("dsum").textContent) break; }
      out.ran=!el.hidden;
      if(!out.ran){ out.stateText=(document.getElementById("stateBody")||{}).textContent||""; return JSON.stringify(out); }
      // افتح لوحة التخطيط
      const tab=[...document.querySelectorAll("#viewtabs .vtab")].find(b=>b.dataset.view==="layout");
      tab.click();
      for(let i=0;i<40;i++){ await sleep(500); if(document.querySelectorAll("#layboxes .laybox").length>=8) break; }
      out.boxes=[...document.querySelectorAll("#layboxes .laybox")].map(b=>{const r=b.getBoundingClientRect();
        return {el:b.dataset.el, w:Math.round(r.width), h:Math.round(r.height), left:Math.round(r.left), top:Math.round(r.top)};});
      const pad=document.getElementById("sheetpad").getBoundingClientRect();
      out.pad={w:Math.round(pad.width), h:Math.round(pad.height)};
      const fire=(node,type,x,y)=>{ const e=new PointerEvent(type,{bubbles:true,cancelable:true,clientX:x,clientY:y,pointerId:1,isPrimary:true}); node.dispatchEvent(e); };
      // ١) اسحب صندوق العنوان ٤٠ بكسل يمينًا و٣٠ لأسفل
      const t=document.querySelector('#layboxes .laybox[data-el="title"]');
      const tr=t.getBoundingClientRect();
      fire(t,"pointerdown",tr.left+20,tr.top+10);
      document.getElementById("layboxes").dispatchEvent(new PointerEvent("pointermove",{bubbles:true,clientX:tr.left+60,clientY:tr.top+40,pointerId:1}));
      document.getElementById("layboxes").dispatchEvent(new PointerEvent("pointerup",{bubbles:true,clientX:tr.left+60,clientY:tr.top+40,pointerId:1}));
      await sleep(300);
      // ٢) قِس المفتاح من المقبض
      const lg=document.querySelector('#layboxes .laybox[data-el="legend"]');
      lg.click();
      const rs=lg.querySelector(".rs"); const rr=rs.getBoundingClientRect();
      fire(rs,"pointerdown",rr.left+20,rr.top+20);
      document.getElementById("layboxes").dispatchEvent(new PointerEvent("pointermove",{bubbles:true,clientX:rr.left+50,clientY:rr.top+20,pointerId:1}));
      document.getElementById("layboxes").dispatchEvent(new PointerEvent("pointerup",{bubbles:true,clientX:rr.left+50,clientY:rr.top+20,pointerId:1}));
      await sleep(300);
      // ٣) أخفِ الأرقام
      document.querySelector('#laychips .laychip[data-el="numbers"]').click();
      document.getElementById("layHide").click();
      await sleep(200);
      // ٤) اكتب عنوانًا
      document.querySelector('#laychips .laychip[data-el="title"]').click();
      document.getElementById("layText").value="خريطة المعادي — تجربة";
      document.getElementById("layTextApply").click();
      await sleep(400);
      out.layout=localStorage.getItem("mx-layout");
      out.hiddenNumbers=document.querySelector('#laychips .laychip[data-el="numbers"]').className;
      out.info=(document.getElementById("layoutInfo")||{}).textContent;
      const rsBtn=document.querySelector('#layboxes .laybox[data-el="title"]');
      out.titleBox={left:Math.round(rsBtn.getBoundingClientRect().left), top:Math.round(rsBtn.getBoundingClientRect().top)};
      return JSON.stringify(out);
    })()
    """
    res = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True})
    print(res.get("result", {}).get("result", {}).get("value"))
    time.sleep(2)
    shot = ws.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
    open(out, "wb").write(base64.b64decode(shot["result"]["data"]))
    print(json.dumps({"png": out}))


main()
