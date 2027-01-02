#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جسر صغير بين فحوص B والصفحة الحيّة: يسأل سؤالًا كما يسأله إنسان، ويعيد ما
طُبع. يُستعمل في الفحوص التي تقيس السلوك على المنتج المخدوم لا على ملف مصدر.

المتصفح: CDP على المنفذ 9489. إن لم يكن هناك متصفح فالفحص خطأ لا نجاح — نفس
قاعدة B2 مع الـWorker.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import cdp  # noqa: E402

SITE = os.environ.get("MIDEX_SITE", "https://ahmed-fox873.github.io/midex-py/")
PORT = int(os.environ.get("CDP_PORT", "9489"))

ASK = '''(async()=>{const s=ms=>new Promise(r=>setTimeout(r,ms));
 window.__placeTrace=[];
 const a=document.getElementById("ask"); a.value=__Q__; a.dispatchEvent(new Event("input",{bubbles:true}));
 await s(300); document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
 for(let k=0;k<90;k++){await s(500); const st=document.getElementById("state"),r=document.getElementById("result"),q=document.getElementById("question");
   if(!st.hidden||!r.hidden||(!q.hidden&&q.innerText.trim()))break;}
 await s(700);
 const ok=!document.getElementById("result").hidden;
 const g=(id)=>{const e=document.getElementById(id); return e?String(e.innerText||"").replace(/\\s+/g," "):"";};
 return JSON.stringify({ok:ok, figures:g("figures").slice(0,400), decision:g("decision").slice(0,900),
   state:g("state").slice(0,300), question:g("question").slice(0,300)});})()'''


def ask(query, site=None, timeout=90):
    cdp.PORT = PORT
    try:
        page = next(t for t in cdp.http("/json/list") if t.get("type") == "page")
    except Exception as exc:
        raise RuntimeError("no browser on port %d: %s" % (PORT, exc))
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Page.enable"); ws.call("Runtime.enable")
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 412, "height": 900, "deviceScaleFactor": 1, "mobile": True})
    ws.call("Page.navigate", {"url": (site or SITE) + ("&" if "?" in (site or SITE) else "?") + "v=%d" % int(time.time() * 1000)})
    time.sleep(4.5)
    r = ws.call("Runtime.evaluate", {"expression": ASK.replace("__Q__", json.dumps(query)),
                                     "awaitPromise": True, "returnByValue": True, "timeout": timeout * 1000})
    val = r.get("result", {}).get("result", {}).get("value")
    if not val:
        raise RuntimeError("no value from the page")
    return json.loads(val)
