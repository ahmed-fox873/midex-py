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
const patch = (st) => {
  let n = 0;
  for (const l of st.layers || []) {
    const lay = l.layout;
    if (lay && "text-field" in lay && JSON.stringify(lay["text-field"]).indexOf('"name') >= 0) {
      lay["text-field"] = ["coalesce", ["get", "name:ar"], ["get", "name"]];
      n++;
    }
  }
  return n;
};
const patched = JSON.parse(JSON.stringify(base));
patch(patched);
const bbox = [31.2200, 29.9300, 31.3200, 29.9900];
const textLayers = (st) => (st.layers || []).filter((l) => l.layout && "text-field" in l.layout).map((l) => l.id);
async function count(st, w, h) {
  const holder = document.createElement("div");
  holder.style.cssText = "position:fixed;left:-30000px;top:0;width:" + w + "px;height:" + h + "px;";
  document.body.appendChild(holder);
  const m = new window.maplibregl.Map({
    container: holder, style: st, bounds: [[bbox[0], bbox[1]], [bbox[2], bbox[3]]],
    fitBoundsOptions: { padding: 0, animate: false }, interactive: false, attributionControl: false, pixelRatio: 1,
  });
  await new Promise((r) => { m.on("idle", r); setTimeout(r, 20000); });
  const ids = new Set();
  const feats = m.queryRenderedFeatures({ layers: textLayers(st) });
  for (const f of feats) ids.add(f.layer.id + "|" + (f.properties && (f.properties.name || f.properties.ref || f.id)));
  const res = { total: feats.length, unique: ids.size };
  m.remove();
  holder.remove();
  return res;
}
const latin = await count(base, 1754, 1240);
const arabic = await count(patched, 1754, 1240);
return JSON.stringify({ latin: latin, arabic: arabic });
