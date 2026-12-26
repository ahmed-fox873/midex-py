#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يفتح الصفحة المحلية، يشغّل سؤالًا، ثم يأخذ الكود من تبويباته الأربعة
ويحفظه في /tmp/e_<target>.py ليفحصه py_compile. لا يقول «سليم» بلا فحص.
الاستخدام: python3 tools/codecheck.py [السؤال]"""
import json, sys, time, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp
cdp.PORT = 9489
Q = sys.argv[1] if len(sys.argv) > 1 else "كثافة الصيدليات في القاهرة"
page = next(t for t in cdp.http("/json/list") if t.get("type") == "page")
ws = cdp.WS(page["webSocketDebuggerUrl"]); ws.call("Page.enable"); ws.call("Runtime.enable")
ws.call("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 1, "mobile": True})
ws.call("Page.navigate", {"url": "http://127.0.0.1:8293/?v=cc%d" % int(time.time())}); time.sleep(3.2)
def ev(js, aw=False):
    r = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": aw, "returnByValue": True, "timeout": 60000}).get("result", {})
    if r.get("exceptionDetails"): raise RuntimeError(str(r["exceptionDetails"])[:200])
    return r.get("result", {}).get("value")
ev('''(async()=>{const s=(ms)=>new Promise(r=>setTimeout(r,ms));
 document.getElementById("ask").value=%s;
 document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
 for(let k=0;k<40;k++){await s(500); if(!document.getElementById("result").hidden)break;}
 await s(700); document.querySelector('.vtab[data-view="code"]').click(); await s(1500); return 1;})()''' % json.dumps(Q), True)
for tgt in ("arc", "qgis", "pyt", "qgisalg"):
    code = ev('''(async()=>{const s=(ms)=>new Promise(r=>setTimeout(r,ms));
     document.querySelector('.tab[data-target="%s"]').click(); await s(1200);
     return document.getElementById("code").innerText;})()''' % tgt, True)
    open("/tmp/e_%s.py" % tgt, "w", encoding="utf-8").write(code or "")
    print(tgt, len(code or ""))
