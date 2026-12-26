(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const out={};
  const errs=[]; window.addEventListener("error",(e)=>errs.push(String(e.message)+" @ "+(e.error&&e.error.stack?String(e.error.stack).split("\n").slice(0,4).join(" | "):"")));
  const origErr=console.error; console.error=function(){ errs.push("console:"+Array.from(arguments).map(String).join(" ").slice(0,300)); return origErr.apply(this,arguments); };
  // synthetic spec so the upload path has a place to attach to
  const spec={place:{name_ar:"المعادي",name_en:"Maadi",bbox:[31.24,29.94,31.33,29.99],bounded:true,boundaryKind:"حدود",areaKm2:40,polygon:{type:"Polygon",coordinates:[[[31.245,29.945],[31.325,29.945],[31.325,29.992],[31.245,29.992],[31.245,29.945]]]}},
    subject:{key:"mosque",ar1:"مسجد",arP:"مساجد",en1:"mosque",enP:"mosques"},family:"density",request:"اختبار"};
  window.MX.ui.state.spec=spec;
  document.getElementById("result").hidden=false;
  const inp=document.getElementById("file");
  async function feed(url,name,type){
    const res=await fetch(url);
    const buf=await res.arrayBuffer();
    const f=new File([buf], name, {type:type||""});
    const dt=new DataTransfer(); dt.items.add(f); inp.files=dt.files;
    inp.dispatchEvent(new Event("change",{bubbles:true}));
    await sleep(2500);
    const info=(document.getElementById("uploadInfo")||{}).textContent||"";
    const p=window.MX.ui.state.spec.place;
    return {info:info, kind:p.boundaryKind, source:p.boundarySource, area:p.areaKm2, pts:p.boundaryPoints};
  }
  out.zip = await feed("/_test/maadi2.zip","maadi2.zip","application/zip");
  out.nodbf = await feed("/_test/nodbf.zip","nodbf.zip","application/zip");
  out.kml = await feed("/_test/multi.kml","multi.kml","application/vnd.google-earth.kml+xml");
  out.errs=errs;
  return JSON.stringify(out);
})()
