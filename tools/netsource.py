import json, sys, time
sys.path.insert(0, "/workspace/midex/tools")
import cdp
cdp.PORT = 9489

page = next(t for t in cdp.http("/json/list") if t.get("type") == "page")
ws = cdp.WS(page["webSocketDebuggerUrl"])
ws.call("Page.enable"); ws.call("Runtime.enable")
ws.call("Emulation.setDeviceMetricsOverride", {"width": 412, "height": 900, "deviceScaleFactor": 1, "mobile": True})

WRAP = r"""
(() => {
  window.__net = [];
  const of = window.fetch;
  window.fetch = async function (u, o) {
    const url = String(u && u.url ? u.url : u);
    const t0 = performance.now();
    try {
      const r = await of.apply(this, arguments);
      let n = null;
      try { const c = r.clone(); const txt = await c.text(); n = txt.length; } catch (e) {}
      window.__net.push({ url: url.slice(0, 160), status: r.status, bytes: n, ms: Math.round(performance.now() - t0) });
      return r;
    } catch (e) {
      window.__net.push({ url: url.slice(0, 160), err: String(e), ms: Math.round(performance.now() - t0) });
      throw e;
    }
  };
  return "wrapped";
})()
"""

ASK = r"""
(async () => {
  const s = ms => new Promise(r => setTimeout(r, ms));
  const a = document.getElementById("ask");
  a.value = __Q__; a.dispatchEvent(new Event("input", {bubbles: true}));
  await s(250);
  document.getElementById("askform").dispatchEvent(new Event("submit", {cancelable: true, bubbles: true}));
  for (let k = 0; k < 80; k++) {
    await s(500);
    const st = document.getElementById("state"), r = document.getElementById("result"), q = document.getElementById("question");
    if (!st.hidden || !r.hidden || (!q.hidden && q.innerText.trim())) break;
  }
  await s(800);
  const ok = !document.getElementById("result").hidden;
  const meta = document.getElementById("rmeta") ? document.getElementById("rmeta").innerText : "";
  const txt = ok ? document.getElementById("figures").innerText : document.getElementById("state").innerText;
  return JSON.stringify({ ok: ok, meta: meta.replace(/\s+/g, " ").slice(0, 220),
    txt: String(txt || "").replace(/\s+/g, " ").slice(0, 200), net: window.__net });
})()
"""

CACHE_STATE = r"""
(() => {
  const out = { keys: 0, layers: [], boundary: [], now: Date.now() };
  try {
    for (const k of Object.keys(localStorage)) {
      if (k.startsWith("mx-cache:")) {
        out.keys++;
        try { const o = JSON.parse(localStorage.getItem(k));
          out.layers.push({ k: k.slice(0, 60), ageS: Math.round((Date.now() - (o.at || 0)) / 1000),
            n: (o.value && (o.value.features || o.value.elements || [])).length || null }); } catch (e) {}
      }
      if (k.startsWith("mx-b:")) out.boundary.push(k.slice(0, 40));
    }
    out.lastgood = localStorage.getItem("mx-lastgood");
  } catch (e) { out.err = String(e); }
  return JSON.stringify(out);
})()
"""

QUERIES = sys.argv[1:] or ["كثافة الصيدليات في المنصورة"]
for q in QUERIES:
    ws.call("Page.navigate", {"url": "http://127.0.0.1:8293/?v=%d" % int(time.time() * 1000)})
    time.sleep(4.5)
    print("== cache before:", ws.call("Runtime.evaluate", {"expression": CACHE_STATE, "returnByValue": True})["result"]["result"]["value"][:400])
    ws.call("Runtime.evaluate", {"expression": WRAP, "returnByValue": True})
    r = ws.call("Runtime.evaluate", {"expression": ASK.replace("__Q__", json.dumps(q)),
                                     "awaitPromise": True, "returnByValue": True, "timeout": 120000})
    v = r.get("result", {}).get("result", {}).get("value")
    d = json.loads(v) if v else {}
    print("Q:", q, "ok=", d.get("ok"))
    print("  meta:", d.get("meta"))
    print("  txt :", d.get("txt"))
    for e in (d.get("net") or []):
        print("  net:", json.dumps(e, ensure_ascii=False))
