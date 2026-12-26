#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يختبر توصيل طبقة الذكاء الاصطناعي بلا مفتاح حقيقي: يحقن ردًّا ثابتًا من المزوّد،
ثم يتحقق أن الخطة جاءت من النموذج، وأن المفتاح المرفوض يعيد القواعد ويقول ذلك.
    python3 ai-probe.py <url>
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp

PORT = int(os.environ.get("CDP_PORT", "9222"))
cdp.PORT = PORT

PLAN = {
    "state": "ready", "index": None, "family": "density",
    "place": {"name": "المعادي"}, "subject": "pharmacy", "anchor": None, "year": None,
    "params": {}, "question": None, "reason": None,
    "fields": {
        "place": {"source": "sentence", "confidence": 0.93, "why": "«في المعادي» صريحة"},
        "subject": {"source": "sentence", "confidence": 0.9, "why": "«صيدليا» إملاء «صيدلية»"},
        "family": {"source": "default", "confidence": 0.6, "why": "لم يسمِّ تحليلًا"},
    },
}
BODY = json.dumps({"candidates": [{"content": {"parts": [{"text": json.dumps(PLAN, ensure_ascii=False)}]}}]}, ensure_ascii=False)

INJECT = """
window.__aiCalls = [];
window.__aiFail = false;
(() => {
  const of = window.fetch;
  window.fetch = function(u, o) {
    const s = String((u && u.url) || u);
    if (s.indexOf("generativelanguage.googleapis.com") >= 0 || s.indexOf("api.openai.com") >= 0) {
      window.__aiCalls.push({ url: s, body: (o && o.body) || "" });
      if (window.__aiFail) return Promise.resolve(new Response("bad key", { status: 400 }));
      return Promise.resolve(new Response(%s, { status: 200, headers: { "Content-Type": "application/json" } }));
    }
    if (/overpass|api\\.openstreetmap\\.org/.test(s)) {
      return Promise.resolve(new Response(JSON.stringify({ version: 0.6, osm3s: { timestamp_osm_base: "2026-12-23T19:00:00Z" },
        elements: [{ type: "node", id: 1, lat: 29.956, lon: 31.250, tags: { amenity: "pharmacy", name: "صيدلية" } },
                   { type: "node", id: 2, lat: 29.960, lon: 31.255, tags: { amenity: "pharmacy", name: "صيدلية ٢" } },
                   { type: "node", id: 3, lat: 29.963, lon: 31.258, tags: { amenity: "pharmacy", name: "صيدلية ٣" } }] }),
        { status: 200, headers: { "Content-Type": "application/json" } }));
    }
    return of.apply(window, arguments);
  };
})();
""" % json.dumps(BODY, ensure_ascii=False)


def main():
    url = sys.argv[1]
    tabs = cdp.http("/json/list")
    page = next(t for t in tabs if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Page.enable")
    ws.call("Runtime.enable")
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 344, "height": 740, "deviceScaleFactor": 2, "mobile": True})
    ws.call("Page.addScriptToEvaluateOnNewDocument", {"source": INJECT})
    ws.call("Page.navigate", {"url": url})
    time.sleep(7)
    ws.call("Runtime.evaluate", {"expression": "localStorage.setItem('mx-ai-key','test-key-123')"})

    js = r"""
    (async () => {
      const s=(ms)=>new Promise(r=>setTimeout(r,ms));
      const el=document.getElementById("result");
      document.getElementById("ask").value="صيدليا في المعادي";
      document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
      for(let i=0;i<30;i++){ await s(1000); if(!el.hidden && document.getElementById("dsum").textContent) break; }
      const steps=[...document.querySelectorAll("#steps li")].map(n=>n.textContent.trim());
      return JSON.stringify({calls:(window.__aiCalls||[]).length, result:!el.hidden,
        dsum:(document.getElementById("dsum")||{}).textContent||"",
        steps:steps.slice(0,4), keyState:(document.getElementById("aiKeyState")||{}).textContent||""});
    })()
    """
    r = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True})
    print("MODEL", r.get("result", {}).get("result", {}).get("value"))

    # المفتاح المرفوض: 400 ← تعود القواعد ويُقال ذلك
    ws.call("Runtime.evaluate", {"expression": "window.__aiFail = true; document.getElementById('newBtn').click();"})
    time.sleep(1)
    js2 = r"""
    (async () => {
      const s=(ms)=>new Promise(r=>setTimeout(r,ms));
      const el=document.getElementById("result");
      document.getElementById("ask").value="صيدليات المعادي";
      document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
      for(let i=0;i<30;i++){ await s(1000); if(!el.hidden && document.getElementById("dsum").textContent) break; }
      const steps=[...document.querySelectorAll("#steps li")].map(n=>n.textContent.trim());
      return JSON.stringify({calls:(window.__aiCalls||[]).length, result:!el.hidden,
        steps:steps.slice(0,3)});
    })()
    """
    r2 = ws.call("Runtime.evaluate", {"expression": js2, "awaitPromise": True, "returnByValue": True})
    print("FALLBACK", r2.get("result", {}).get("result", {}).get("value"))


main()
