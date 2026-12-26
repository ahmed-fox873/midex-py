(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const errs=[]; window.addEventListener("error",(e)=>errs.push(String(e.message)));
  // minimal spec + result, no network
  const ring=[[31.28,29.955],[31.31,29.955],[31.31,29.975],[31.28,29.975],[31.28,29.955]];
  const pts=[[31.285,29.960],[31.290,29.963],[31.295,29.966],[31.300,29.969],[31.292,29.971]];
  const spec={place:{name_ar:"المعادي",name_en:"Maadi",bbox:[31.28,29.955,31.31,29.975],bounded:true,boundaryKind:"حدود",boundarySource:"اختبار",areaKm2:9.5,polygon:{type:"Feature",properties:{},geometry:{type:"Polygon",coordinates:[ring]}}},
    subject:{key:"mosque",ar1:"مسجد",arP:"مساجد",en1:"mosque",enP:"mosques"},family:"density",request:"اختبار"};
  const result={counts:{subject:pts.length},figures:[{value:pts.length,ar:"مسجد",en:"mosque"}],geo:{type:"FeatureCollection",features:pts.map(p=>({type:"Feature",properties:{layer:"subject",cls:"mosque"},geometry:{type:"Point",coordinates:p}}))}};
  // make the drawer visible without a run, then use the real layout editor
  window.MX.ui.state.spec=spec; window.MX.ui.state.result=result;
  document.getElementById("result").hidden=false;
  document.getElementById("viewtabs").hidden=false;
  document.querySelector('#viewtabs .vtab[data-view="layout"]').click();
  document.getElementById("result").dataset.state="full";
  await sleep(300);
  const pad=document.getElementById("layoutpad"), chip=document.getElementById("chipNorth");
  const r=pad.getBoundingClientRect();
  const ev=(fx,fy)=>({clientX:r.left+fx*r.width, clientY:r.top+fy*r.height, pointerId:1, bubbles:true});
  chip.dispatchEvent(new PointerEvent("pointerdown", ev(0.9,0.08)));
  pad.dispatchEvent(new PointerEvent("pointermove", ev(0.45,0.4)));
  pad.dispatchEvent(new PointerEvent("pointerup", ev(0.45,0.4)));
  await sleep(200);
  const out={layout:JSON.parse(JSON.stringify(window.MX.ui.state.layout||{})), info:(document.getElementById("layoutInfo")||{}).textContent||"", errs};
  const a=await MX.figure.compose({spec,result,lang:"ar",dpi:100,paper:"a4",basemap:"none",title:"اختبار",layout:{}});
  const b=await MX.figure.compose({spec,result,lang:"ar",dpi:100,paper:"a4",basemap:"none",title:"اختبار",layout:window.MX.ui.state.layout});
  const da=a.getContext("2d").getImageData(0,0,a.width,a.height).data, db=b.getContext("2d").getImageData(0,0,b.width,b.height).data;
  let diff=0; for(let i=0;i<da.length;i+=4){ if(Math.abs(da[i]-db[i])>8) diff++; }
  out.pixelsDiff=diff; out.dims=a.width+"x"+a.height;
  // where is the arrow in each? count dark pixels in the top-right quadrant vs centre
  const dark=(ctx,w,h,x0,y0,x1,y1)=>{ const d=ctx.getImageData(x0,y0,x1-x0,y1-y0).data; let n=0; for(let i=0;i<d.length;i+=4){ if(d[i]<60&&d[i+1]<60&&d[i+2]<60) n++; } return n; };
  out.darkTopRight={before:dark(a.getContext("2d"),a.width,a.height,Math.round(a.width*0.7),0,a.width,Math.round(a.height*0.3)),
                    after:dark(b.getContext("2d"),b.width,b.height,Math.round(b.width*0.7),0,b.width,Math.round(b.height*0.3))};
  out.darkCentre={before:dark(a.getContext("2d"),a.width,a.height,Math.round(a.width*0.35),Math.round(a.height*0.35),Math.round(a.width*0.6),Math.round(a.height*0.55)),
                  after:dark(b.getContext("2d"),b.width,b.height,Math.round(b.width*0.35),Math.round(b.height*0.35),Math.round(b.width*0.6),Math.round(b.height*0.55))};
  return JSON.stringify(out);
})()
