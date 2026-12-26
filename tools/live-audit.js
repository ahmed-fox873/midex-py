(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const out={}; const errs=[]; window.addEventListener("error",(e)=>errs.push(String(e.message)));
  const dl=[]; const oc=HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click=function(){ dl.push(this.download||"(none)"); return oc.apply(this,arguments); };
  // upload points (no network needed for the subject)
  const res=await fetch("/_test/points.geojson").catch(()=>null);
  if(res){
    const inp=document.getElementById("file");
    const f=new File([await res.text()],"points.geojson",{type:"application/geo+json"});
    const dt=new DataTransfer(); dt.items.add(f); inp.files=dt.files; inp.dispatchEvent(new Event("change",{bubbles:true}));
    await sleep(1500);
    out.upload=(document.getElementById("uploadInfo")||{}).textContent||"";
  }
  document.getElementById("ask").value="مساجد المعادي";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  for(let i=0;i<50;i++){ await sleep(1000); if(!document.getElementById("result").hidden||!document.getElementById("state").hidden) break; }
  out.ran=!document.getElementById("result").hidden;
  out.state=(document.getElementById("state").hidden?"":document.getElementById("stateBody").textContent.slice(0,100));
  if(out.ran){
    out.figures=(document.getElementById("figures")||{}).textContent||"";
    for(const t of ["map","sheet","layout","code"]){ document.querySelector('#viewtabs .vtab[data-view="'+t+'"]').click(); await sleep(300); }
    document.querySelector('#viewtabs .vtab[data-view="sheet"]').click();
    document.getElementById("result").dataset.state="full"; await sleep(300);
    document.getElementById("dlCsv").click(); await sleep(500);
    document.getElementById("dlGeo").click(); await sleep(500);
    document.getElementById("pngBtn").click();
    for(let i=0;i<40;i++){ await sleep(1000); if(/نزل/.test(document.getElementById("pngBtn").textContent)) break; }
    out.png=document.getElementById("pngBtn").textContent.trim();
  }
  out.dl=dl; out.errs=errs; out.build=(document.getElementById("build")||{}).textContent||"";
  return JSON.stringify(out);
})()
