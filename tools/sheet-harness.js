(async () => {
  const pack = await MX.pack.load({ url: "/eg-adm2.json" });
  const hit = MX.pack.byName(pack, "Maadi") || MX.pack.containing(pack, 31.285, 29.96);
  const raw = hit.ring || (hit.rings && hit.rings[0]) || (hit.r && hit.r[0]);
  const ring = typeof raw === "string" ? MX.pack.decodeRing(raw) : raw;
  if (!ring) return JSON.stringify({ ok:false, keys:Object.keys(hit) });
  const bbox = [Math.min(...ring.map(p=>p[0])), Math.min(...ring.map(p=>p[1])), Math.max(...ring.map(p=>p[0])), Math.max(...ring.map(p=>p[1]))];
  const inside = (x,y) => { let c=false; for(let i=0,j=ring.length-1;i<ring.length;j=i++){ const [xi,yi]=ring[i],[xj,yj]=ring[j]; if(((yi>y)!=(yj>y)) && (x < (xj-xi)*(y-yi)/(yj-yi)+xi)) c=!c; } return c; };
  const pts=[]; let guard=0;
  while (pts.length < 15 && guard++ < 4000) { const x=bbox[0]+Math.random()*(bbox[2]-bbox[0]), y=bbox[1]+Math.random()*(bbox[3]-bbox[1]); if (inside(x,y)) pts.push([x,y]); }
  const spec = { place:{ name_ar:"المعادي", name_en:"Maadi", bbox, bounded:true, boundaryKind:"قسم Maadi", boundarySource:"geoBoundaries ADM2 · CAPMAS", areaKm2:24.74, polygon:{ type:"Feature", properties:{}, geometry:{ type:"Polygon", coordinates:[ring] } } },
    subject:{ key:"mosque", ar1:"مسجد", arP:"مساجد", en1:"mosque", enP:"mosques" }, family:"density", analysis:"density" };
  const result = { counts:{ subject: pts.length }, geo:{ type:"FeatureCollection", features: pts.map(p=>({ type:"Feature", properties:{ layer:"subject", cls:"mosque" }, geometry:{ type:"Point", coordinates:p } })) } };
  const out = {};
  for (const dpi of [100, 300]) {
    const cv = await MX.figure.compose({ spec, result, lang:"ar", dpi, paper:"a4", basemap:"osm",
      title:"كثافة النقاط: مسجد في المعادي", subtitle:"المكان: المعادي · قسم Maadi · ٢٣ ديسمبر ٢٠٢٦، ٠٤:٣٤ م · geoBoundaries ADM2 · CAPMAS · 24.74 كم² · 14 مسجدًا",
      attribution:"OpenStreetMap contributors (ODbL) · geoBoundaries ADM2 · CAPMAS",
      footnote:"WGS 84 · Web Mercator (EPSG:3857) · رموز حسب صنف المعلم", stamp:"Midex Py" });
    out[dpi] = { dims: cv.width+"x"+cv.height, png: cv.toDataURL("image/png") };
  }
  const dbg = { items: MX.figure.legendItems(spec, result, "ar").map(i=>i.kind+":"+(i.label||i.cls)), lg: window.__lg };
  return JSON.stringify({ ok:true, dbg, pts: pts.length, d100: out[100].dims, png100: out[100].png, d300: out[300].dims, png300: out[300].png });
})()
