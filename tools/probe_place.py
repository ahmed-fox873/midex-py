import json, sys, time
sys.path.insert(0, "/workspace/midex/tools")
import cdp
cdp.PORT = 9489
page = next(t for t in cdp.http("/json/list") if t.get("type") == "page")
ws = cdp.WS(page["webSocketDebuggerUrl"])
ws.call("Page.enable"); ws.call("Runtime.enable"); ws.call("Network.enable")
ws.call("Network.setCacheDisabled", {"cacheDisabled": True})
ws.call("Emulation.setDeviceMetricsOverride", {"width": 412, "height": 900, "deviceScaleFactor": 1, "mobile": True})

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8293/"
QUERIES = sys.argv[2:] or ["عدد الصيدليات داخل ١ كم من المدارس في عمّان"]

RUN = '''(async()=>{const s=ms=>new Promise(r=>setTimeout(r,ms));
 window.__placeTrace=[];
 const a=document.getElementById("ask"); a.value=__Q__; a.dispatchEvent(new Event("input",{bubbles:true}));
 await s(300); document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
 for(let k=0;k<70;k++){await s(500); const st=document.getElementById("state"),r=document.getElementById("result"),q=document.getElementById("question"); if(!st.hidden||!r.hidden||(!q.hidden&&q.innerText.trim()))break;}
 await s(700);
 const ok=!document.getElementById("result").hidden;
 const txt=(ok?(document.getElementById("decision").innerText+" || "+document.getElementById("figures").innerText):(document.getElementById("state").innerText+" "+document.getElementById("question").innerText)).replace(/\\s+/g," ").slice(0,330);
 return JSON.stringify({ok:ok,txt:txt,trace:window.__placeTrace});})()'''

for q in QUERIES:
    ws.call("Page.navigate", {"url": BASE + "?v=%d" % int(time.time() * 1000)})
    time.sleep(5)
    r = ws.call("Runtime.evaluate", {"expression": RUN.replace("__Q__", json.dumps(q)),
                                     "awaitPromise": True, "returnByValue": True, "timeout": 90000})
    v = r.get("result", {}).get("result", {}).get("value")
    d = json.loads(v) if v else {"ok": False, "txt": "no value", "trace": []}
    print(("PASS " if d["ok"] else "FAIL ") + q)
    print("   " + d["txt"])
    for t in d.get("trace", []):
        print("   trace: " + json.dumps(t, ensure_ascii=False)[:220])
