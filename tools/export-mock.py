#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تصدير ورقة بلا شبكة: يحقن ردًّا ثابتًا لـOverpass (عشرون مسجدًا داخل المعادي)
قبل تحميل الصفحة، ثم يشغّل الطلب ويأخذ بايتات PNG من رابط التنزيل.
    python3 export-mock.py <url> <out.png> [request]
"""
import base64, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp

PORT = int(os.environ.get("CDP_PORT", "9222"))
cdp.PORT = PORT

MOCK = {"version": 0.6, "generator": "mock",
        "osm3s": {"timestamp_osm_base": "2026-12-23T19:00:00Z", "copyright": "mock"},
        "elements": []}
for i in range(20):
    lat = 29.9540 + (i % 5) * 0.0032
    lon = 31.2450 + (i // 5) * 0.0045
    MOCK["elements"].append({"type": "node", "id": 1000 + i, "lat": round(lat, 5), "lon": round(lon, 5),
                             "tags": {"amenity": "place_of_worship", "religion": "muslim",
                                      "name": "Mosque %d" % i, "name:ar": "مسجد %d" % i}})

INJECT = ("window.__mockOverpass = %s;\n"
          "(() => { const of = window.fetch;\n"
          "  window.fetch = function(u, o) {\n"
          "    const s = String((u && u.url) || u);\n"
          "    if (/overpass|api\\.openstreetmap\\.org/.test(s)) {\n"
          "      return Promise.resolve(new Response(JSON.stringify(window.__mockOverpass),\n"
          "        { status: 200, headers: { 'Content-Type': 'application/json' } }));\n"
          "    }\n"
          "    return of.apply(window, arguments);\n"
          "  };\n"
          "})();\n") % json.dumps(MOCK)


def main():
    url, out = sys.argv[1], sys.argv[2]
    req = sys.argv[3] if len(sys.argv) > 3 else "مساجد المعادي"
    tabs = cdp.http("/json/list")
    page = next(t for t in tabs if t.get("type") == "page")
    ws = cdp.WS(page["webSocketDebuggerUrl"])
    ws.call("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 2, "mobile": True})
    ws.call("Page.enable")
    ws.call("Runtime.enable")
    ws.call("Page.addScriptToEvaluateOnNewDocument", {"source": INJECT})
    ws.call("Page.navigate", {"url": url})
    time.sleep(7)
    lay = os.environ.get("LAYOUT_JSON")
    if lay:
        ws.call("Runtime.evaluate", {"expression": "localStorage.setItem('mx-layout', %s)" % json.dumps(lay)})
        ws.call("Page.navigate", {"url": url})
        time.sleep(7)
    js = r"""
    (async () => {
      const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
      document.getElementById("ask").value=%s;
      document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
      const el=document.getElementById("result"), st=document.getElementById("state");
      for(let i=0;i<40;i++){ await sleep(1000);
        if((!el.hidden && document.getElementById("dsum").textContent) || !st.hidden) break; }
      return JSON.stringify({result:!el.hidden, dsum:(document.getElementById("dsum")||{}).textContent||"",
        stateTitle:(document.getElementById("stateTitle")||{}).textContent||"",
        stateBody:((document.getElementById("stateBody")||{}).textContent||"").slice(0,200)});
    })()
    """ % json.dumps(req, ensure_ascii=False)
    r = ws.call("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True})
    print("RUN", r.get("result", {}).get("result", {}).get("value"))
    js3 = r"""
    (async () => {
      const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
      window.__grab=null;
      const orig=HTMLAnchorElement.prototype.click;
      HTMLAnchorElement.prototype.click=function(){ try{ if(this.href) window.__grab=this.href; }catch(e){} };
      document.getElementById("pngBtn").click();
      for(let i=0;i<70;i++){ await sleep(1000); if(window.__grab) break; }
      HTMLAnchorElement.prototype.click=orig;
      if(!window.__grab) return JSON.stringify({err:"no link", btn:document.getElementById("pngBtn").textContent,
        state:((document.getElementById("stateBody")||{}).textContent||"").slice(0,200)});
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
    print("EXPORT", head)
    if b64:
        open(out, "wb").write(base64.b64decode(b64))
        print(json.dumps({"file": out, "bytes": os.path.getsize(out)}))


main()
