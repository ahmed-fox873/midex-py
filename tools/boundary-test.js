(async () => {
  const out = {};
  const ask = document.querySelector("#ask");
  ask.value = "مساجد المعادي";
  ask.dispatchEvent(new Event("input", { bubbles: true }));
  document.querySelector("#go").click();
  await new Promise((r) => { const t = setInterval(() => { if (MX.state && MX.state.result) { clearInterval(t); r(); } }, 500); setTimeout(() => { clearInterval(t); r(); }, 60000); });
  out.before = MX.state && MX.state.spec && MX.state.spec.place ? { kind: MX.state.spec.place.boundaryKind, src: MX.state.spec.place.boundarySource, km2: MX.state.spec.place.boundaryKm2 } : null;
  const gj = { type: "FeatureCollection", features: [{ type: "Feature", properties: { name: "حدود المعادي من ملفي" }, geometry: { type: "Polygon", coordinates: [[[31.245, 29.945], [31.325, 29.945], [31.325, 29.992], [31.245, 29.992], [31.245, 29.945]]] } }] };
  const f = new File([JSON.stringify(gj)], "maadi-user.geojson", { type: "application/geo+json" });
  const inp = document.querySelector("#file");
  const dt = new DataTransfer(); dt.items.add(f); inp.files = dt.files;
  inp.dispatchEvent(new Event("change", { bubbles: true }));
  await new Promise((r) => setTimeout(r, 2500));
  const p = MX.state && MX.state.spec ? MX.state.spec.place : null;
  out.after = p ? { kind: p.boundaryKind, src: p.boundarySource, km2: p.boundaryKm2, pts: p.boundaryPoints, bbox: p.bbox } : null;
  out.info = (document.querySelector("#uploadInfo") || {}).innerText || "";
  out.fig = ((document.querySelector(".figures,.fig") || {}).innerText || "").replace(/\s+/g, " ").slice(0, 80);
  out.area = ((document.querySelector("#arealine") || {}).innerText || "").slice(0, 120);
  return JSON.stringify(out);
})()
