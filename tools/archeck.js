if (!window.maplibregl) {
  await new Promise((res, rej) => {
    const s = document.createElement("script");
    s.src = "maplibre-gl.js";
    s.onload = res;
    s.onerror = rej;
    document.head.appendChild(s);
  });
}
const st = await (await fetch("https://tiles.openfreemap.org/styles/bright")).json();
let patched = 0;
for (const l of st.layers || []) {
  const lay = l.layout;
  if (lay && "text-field" in lay && JSON.stringify(lay["text-field"]).indexOf('"name') >= 0) {
    lay["text-field"] = ["coalesce", ["get", "name:ar"], ["get", "name"]];
    patched++;
  }
}
document.body.innerHTML = "";
document.body.style.margin = "0";
const d = document.createElement("div");
d.style.cssText = "position:fixed;left:0;top:0;width:100%;height:100%";
document.body.appendChild(d);
const m = new window.maplibregl.Map({
  container: d,
  style: st,
  center: [31.2581, 29.9598],
  zoom: 14,
  attributionControl: false,
});
await new Promise((r) => {
  m.on("idle", r);
  setTimeout(r, 20000);
});
const fs = m.queryRenderedFeatures().filter((f) => f.properties && f.properties["name:ar"]);
return JSON.stringify({ patched: patched, featuresWithAr: fs.length, sample: fs.slice(0, 3).map((f) => f.properties["name:ar"]) });
