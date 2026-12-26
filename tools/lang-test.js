(async () => {
  const pack = await MX.pack.load({ url: "/eg-adm2.json" });
  const hit = MX.pack.byName(pack, "Maadi") || MX.pack.containing(pack, 31.285, 29.96);
  const raw = hit.ring || (hit.rings && hit.rings[0]) || (hit.r && hit.r[0]);
  const ring = typeof raw === "string" ? MX.pack.decodeRing(raw) : raw;
  const bbox = [Math.min(...ring.map(p=>p[0])), Math.min(...ring.map(p=>p[1])), Math.max(...ring.map(p=>p[0])), Math.max(...ring.map(p=>p[1]))];
  const inside = (x,y) => { let c=false; for(let i=0,j=ring.length-1;i<ring.length;j=i++){ const [xi,yi]=ring[i],[xj,yj]=ring[j]; if(((yi>y)!=(yj>y)) && (x < (xj-xi)*(y-yi)/(yj-yi)+xi)) c=!c; } return c; };
  const pts=[]; let guard=0;
  while (pts.length < 15 && guard++ < 4000) { const x=bbox[0]+Math.random()*(bbox[2]-bbox[0]), y=bbox[1]+Math.random()*(bbox[3]-bbox[1]); if (inside(x,y)) pts.push([x,y]); }
  const spec = { place:{ name_ar:"المعادي", name_en:"Maadi", bbox, bounded:true, boundaryKind:"Maadi", boundarySource:"geoBoundaries ADM2 · CAPMAS", areaKm2:24.74, polygon:{ type:"Feature", properties:{}, geometry:{ type:"Polygon", coordinates:[ring] } } },
    subject:{ key:"mosque", ar1:"مسجد", arP:"مساجد", en1:"mosque", enP:"mosques" }, family:"density", analysis:"density" };
  const result = { counts:{ subject: pts.length }, geo:{ type:"FeatureCollection", features: pts.map(p=>({ type:"Feature", properties:{ layer:"subject", cls:"mosque" }, geometry:{ type:"Point", coordinates:p } })) } };
  const cv = await MX.figure.compose({ spec, result, lang:"en", dpi:300, paper:"a4", basemap:"openfreemap",
    title:"Mosques in Maadi", subtitle:"Place: Maadi · geoBoundaries ADM2 · 24.74 km²",
    attribution:"OpenStreetMap contributors (ODbL)", footnote:"WGS 84 · Web Mercator (EPSG:3857)", stamp:"Midex Py" });
  return JSON.stringify({ ok:true, dims: cv.width+"x"+cv.height, png: cv.toDataURL("image/png") });
})()
