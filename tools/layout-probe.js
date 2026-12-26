(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const errs=[]; window.addEventListener("error",(e)=>errs.push(String(e.message)));
  document.getElementById("ask").value="مساجد الزمالك";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  for(let i=0;i<40;i++){ await sleep(1000); if(!document.getElementById("result").hidden||!document.getElementById("state").hidden) break; }
  const out={ran:!document.getElementById("result").hidden, errs};
  if(!out.ran){ out.state=document.getElementById("stateBody").textContent.slice(0,90); return JSON.stringify(out); }
  // open layout tab
  document.querySelector('#viewtabs .vtab[data-view="layout"]').click();
  document.getElementById("result").dataset.state="full";
  await sleep(400);
  const pad=document.getElementById("layoutpad"), chip=document.getElementById("chipNorth");
  const r=pad.getBoundingClientRect();
  const at=(fx,fy)=>({clientX:r.left+fx*r.width, clientY:r.top+fy*r.height, pointerId:1, bubbles:true});
  chip.dispatchEvent(new PointerEvent("pointerdown", at(0.9,0.08)));
  pad.dispatchEvent(new PointerEvent("pointermove", at(0.5,0.45)));
  pad.dispatchEvent(new PointerEvent("pointerup", at(0.5,0.45)));
  await sleep(200);
  out.layout=JSON.parse(JSON.stringify(window.MX.ui.state.layout||{}));
  out.info=(document.getElementById("layoutInfo")||{}).textContent||"";
  // prove the export uses it: compose twice and diff
  const spec=window.MX.ui.state.spec, result=window.MX.ui.state.result;
  const a=await MX.figure.compose({spec,result,lang:"ar",dpi:100,paper:"a4",basemap:"none",title:"t",layout:{}});
  const b=await MX.figure.compose({spec,result,lang:"ar",dpi:100,paper:"a4",basemap:"none",title:"t",layout:{north:{fx:0.5,fy:0.45}}});
  const da=a.getContext("2d").getImageData(0,0,a.width,a.height).data;
  const db=b.getContext("2d").getImageData(0,0,b.width,b.height).data;
  let diff=0; for(let i=0;i<da.length;i+=4){ if(Math.abs(da[i]-db[i])>8||Math.abs(da[i+1]-db[i+1])>8) diff++; }
  out.pixelsDiff=diff; out.dims=a.width+"x"+a.height;
  return JSON.stringify(out);
})()
