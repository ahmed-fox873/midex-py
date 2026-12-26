(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const out={pressed:[]}; const errs=[]; window.addEventListener("error",(e)=>errs.push(String(e.message)));
  const dl=[]; const oc=HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click=function(){ dl.push(this.download||"(none)"); return oc.apply(this,arguments); };
  const inp=document.getElementById("file");
  const res=await fetch("/_test/points.geojson");
  const f=new File([await res.text()],"points.geojson",{type:"application/geo+json"});
  const dt=new DataTransfer(); dt.items.add(f); inp.files=dt.files; inp.dispatchEvent(new Event("change",{bubbles:true}));
  await sleep(1200);
  document.getElementById("ask").value="مساجد المعادي";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  for(let i=0;i<50;i++){ await sleep(1000); if(!document.getElementById("result").hidden) break; }
  async function press(sel,label,wait){ const el=document.querySelector(sel); if(!el){ out.pressed.push({label,missing:true}); return; }
    const before=dl.length; el.click(); await sleep(wait||400); out.pressed.push({label, ok:true, dl:dl.length-before}); }
  await press("#lang-en","lang-en",600); await press("#lang-ar","lang-ar",600);
  await press('#viewtabs .vtab[data-view="code"]',"tab-code",600);
  for (const c of ["qgis","pyt","qgisalg","arc"]) await press('#tabs .tab[data-target="'+c+'"]',"code-"+c,300);
  await press("#copyBtn","copy");
  await press("#dlBtn","code-download",600);
  await press('#viewtabs .vtab[data-view="layout"]',"tab-layout",700);
  await press("#layoutApply","layout-apply",900);
  await press("#layoutReset","layout-reset",400);
  await press('#viewtabs .vtab[data-view="map"]',"tab-map",300);
  await press("#handle","handle",400);
  await press("#newBtn","new-run",600);
  out.dl=dl; out.errs=errs;
  return JSON.stringify(out);
})()
