(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const out={steps:[]};
  const errs=[]; window.addEventListener("error",(e)=>errs.push(String(e.message)));
  const dl=[]; const oc=HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click=function(){ dl.push(this.download||"(none)"); return oc.apply(this,arguments); };
  // 1) upload points as the subject (no Overpass needed)
  const inp=document.getElementById("file");
  const res=await fetch("/_test/points.geojson");
  const f=new File([await res.text()],"points.geojson",{type:"application/geo+json"});
  const dt=new DataTransfer(); dt.items.add(f); inp.files=dt.files;
  inp.dispatchEvent(new Event("change",{bubbles:true}));
  await sleep(1500);
  out.uploadInfo=(document.getElementById("uploadInfo")||{}).textContent||"";
  // 2) run
  document.getElementById("ask").value="مساجد المعادي";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  for(let i=0;i<60;i++){ await sleep(1000); if(!document.getElementById("result").hidden||!document.getElementById("state").hidden) break; }
  out.ran=!document.getElementById("result").hidden;
  out.state=(document.getElementById("state").hidden?"":document.getElementById("stateBody").textContent.slice(0,120));
  if(!out.ran) return JSON.stringify(out);
  out.figures=(document.getElementById("figures")||{}).textContent||"";
  // 3) every tab and drawer
  for(const t of ["map","sheet","layout","code"]){ document.querySelector('#viewtabs .vtab[data-view="'+t+'"]').click(); await sleep(250);
    const el=document.querySelector('.view[data-view="'+t+'"]');
    out.steps.push({tab:t, hidden:el?el.hidden:null, drawer:document.getElementById("result").dataset.state}); }
  // 4) downloads
  document.querySelector('#viewtabs .vtab[data-view="sheet"]').click();
  document.getElementById("result").dataset.state="full"; await sleep(300);
  document.getElementById("dlCsv").click(); await sleep(600);
  document.getElementById("dlGeo").click(); await sleep(600);
  document.getElementById("pngBtn").click();
  for(let i=0;i<40;i++){ await sleep(1000); if(/نزل/.test(document.getElementById("pngBtn").textContent)) break; }
  out.png=document.getElementById("pngBtn").textContent.trim();
  document.getElementById("pdfBtn").click();
  for(let i=0;i<40;i++){ await sleep(1000); if(dl.length>=3) break; }
  out.downloads=dl;
  out.errs=errs;
  return JSON.stringify(out);
})()
