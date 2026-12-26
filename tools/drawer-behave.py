#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يتحقّق من سلوك الدرج: الدورة بالنقر، واحترام الإغلاق اليدوي، وترتيب العناصر
على الهاتف مقابل الشاشة العريضة.
    python3 drawer-behave.py <url> <out.png>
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
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 344, "height": 611, "deviceScaleFactor": 2, "mobile": True})
    ws.call("Page.navigate", {"url": url})
    time.sleep(7)
    js = r"""
    (async () => {
      const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
      const el=()=>document.getElementById("result");
      const st=()=>el().dataset.state;
      const h=()=>Math.round(el().getBoundingClientRect().height);
      const ask=(t)=>{ document.getElementById("ask").value=t;
        document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true})); };
      const waitRun=async(prev)=>{ for(let i=0;i<110;i++){ await sleep(1000);
          if(!el().hidden && el().dataset.state) { if(i>1) return true; } } return false; };
      const out={innerWidth:innerWidth, innerHeight:innerHeight};
      ask("مساجد المعادي");
      for(let i=0;i<110;i++){ await sleep(1000); if(!el().hidden && document.getElementById("dsum").textContent) break; }
      out.run1={state:st(), h:h()};
      const handle=document.getElementById("handle");
      handle.click(); await sleep(400); out.afterTap1={state:st(), h:h()};
      handle.click(); await sleep(400); out.afterTap2={state:st(), h:h()};
      // الآن هو مغلق بيده: طلب جديد يجب أن يحترم ذلك
      ask("مساجد المعادي");
      for(let i=0;i<110;i++){ await sleep(1000); if(!el().hidden && document.getElementById("dsum").textContent) break; }
      await sleep(600);
      out.run2AfterUserClose={state:st(), h:h()};
      handle.click(); await sleep(400);
      out.run2ThenTap={state:st(), h:h()};
      const order=(sel)=>{ const v=document.querySelector('.view[data-view="sheet"]');
        return Array.from(v.children).map(n=>n.id||n.className).join(">") + " | decision parent: " + (document.getElementById("decision").parentNode.className||"dbody"); };
      out.orderNarrow=order();
      // شاشة عريضة: الترتيب يجب أن يعود كما كان
      return JSON.stringify(out);
    })()
    """
    res = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True})
    print(res.get("result", {}).get("result", {}).get("value"))
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 800, "deviceScaleFactor": 1, "mobile": False})
    time.sleep(2)
    js2 = r"""
    (() => {
      window.dispatchEvent(new Event("resize"));
      const v=document.querySelector('.view[data-view="sheet"]');
      const out={innerWidth:innerWidth};
      out.orderWide=Array.from(v.children).map(n=>n.id||n.className).join(">");
      const dec=document.getElementById("decision");
      out.decisionParentWide=dec.parentNode.className||dec.parentNode.id;
      out.decisionBeforeFigures = dec.compareDocumentPosition(document.getElementById("figures")) & Node.DOCUMENT_POSITION_FOLLOWING ? true : false;
      out.drawerState=document.getElementById("result").dataset.state;
      return JSON.stringify(out);
    })()
    """
    res2 = ws.call("Runtime.evaluate", {"expression": js2, "returnByValue": True})
    print(res2.get("result", {}).get("result", {}).get("value"))
    shot = ws.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
    open(out, "wb").write(base64.b64decode(shot["result"]["data"]))
    print(json.dumps({"png": out}))


main()
