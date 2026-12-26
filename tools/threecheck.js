if (!window.maplibregl) {
  await new Promise((res, rej) => {
    const s = document.createElement("script");
    s.src = "maplibre-gl.js";
    s.onload = res;
    s.onerror = rej;
    document.head.appendChild(s);
  });
}
const base = await (await fetch("https://tiles.openfreemap.org/styles/bright")).json();
const patched = JSON.parse(JSON.stringify(base));
for (const l of patched.layers || []) {
  const lay = l.layout;
  if (lay && "text-field" in lay && JSON.stringify(lay["text-field"]).indexOf('"name') >= 0) {
    lay["text-field"] = ["coalesce", ["get", "name:ar"], ["get", "name"]];
  }
}
const bbox = [31.2200, 29.9300, 31.3200, 29.9900];
const textLayers = (st) => (st.layers || []).filter((l) => l.layout && "text-field" in l.layout).map((l) => l.id);
async function grab(st) {
  const holder = document.createElement("div");
  holder.style.cssText = "position:fixed;left:-30000px;top:0;width:3158px;height:1404px;";
  document.body.appendChild(holder);
  const m = new window.maplibregl.Map({
    container: holder, style: st, bounds: [[bbox[0], bbox[1]], [bbox[2], bbox[3]]],
    fitBoundsOptions: { padding: 0, animate: false }, interactive: false, attributionControl: false, pixelRatio: 1,
  });
  await new Promise((r) => { m.on("idle", r); setTimeout(r, 20000); });
  const out = [];
  const seen = new Set();
  for (const f of m.queryRenderedFeatures({ layers: textLayers(st) })) {
    const p = f.properties || {};
    const key = f.layer.id + "|" + (p.name || "") + "|" + (p["name:ar"] || "");
    if (seen.has(key)) continue;
    seen.add(key);
    out.push({ layer: f.layer.id, name: p.name || "", ar: p["name:ar"] || "", latin: p["name:latin"] || "", nonlatin: p["name:nonlatin"] || "" });
  }
  m.remove();
  holder.remove();
  return out;
}
const latin = await grab(base);
const arabic = await grab(patched);
const targets = ["farouki", "degla", "salam"];
const find = (arr, t) =>
  arr.filter((f) => (f.name + " " + f.ar + " " + f.latin + " " + f.nonlatin).toLowerCase().indexOf(t) >= 0 ||
    (f.name + f.ar + f.nonlatin).indexOf("الفاروقية") >= 0 && t === "farouki" ||
    (f.name + f.ar + f.nonlatin).indexOf("دجلة") >= 0 && t === "degla" ||
    (f.name + f.ar + f.nonlatin).indexOf("السلام") >= 0 && t === "salam");
const res = {};
for (const t of targets) res[t] = { latin: find(latin, t), arabic: find(arabic, t) };
return JSON.stringify({ counts: { latin: latin.length, arabic: arabic.length }, res: res });
