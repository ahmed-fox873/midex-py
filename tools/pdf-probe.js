(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const out={}; const dl=[]; const oc=HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click=function(){ dl.push({n:this.download||"(none)",h:(this.href||"").slice(0,20)}); return oc.apply(this,arguments); };
  const inp=document.getElementById("file");
  const res=await fetch("/_test/points.geojson");
  const f=new File([await res.text()],"points.geojson",{type:"application/geo+json"});
  const dt=new DataTransfer(); dt.items.add(f); inp.files=dt.files; inp.dispatchEvent(new Event("change",{bubbles:true}));
  await sleep(1200);
  document.getElementById("ask").value="مساجد المعادي";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  for(let i=0;i<50;i++){ await sleep(1000); if(!document.getElementById("result").hidden) break; }
  document.querySelector('#viewtabs .vtab[data-view="sheet"]').click();
  document.getElementById("result").dataset.state="full"; await sleep(300);
  document.getElementById("pdfBtn").click();
  for(let i=0;i<45;i++){ await sleep(1000); if(dl.some(d=>/\.pdf$/.test(d.n))) break; }
  out.downloads=dl;
  // render the same sheet and hand back a small JPEG to look at
  const spec=window.MX.ui.state.spec, result=window.MX.ui.state.result;
  const cv=await MX.figure.compose({spec,result,lang:"ar",dpi:150,paper:"a4",basemap:"none",title:"كثافة نقطية لكل كيلومتر مربع: مسجد في المعادي",layout:window.MX.ui.state.layout||{}});
  out.dims=cv.width+"x"+cv.height;
  out.jpg=cv.toDataURL("image/jpeg",0.55).split(",")[1];
  return JSON.stringify(out);
})()
