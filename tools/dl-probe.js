(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const dl=[]; const errs=[];
  window.addEventListener("error",(e)=>errs.push(String(e.message)));
  window.addEventListener("unhandledrejection",(e)=>errs.push("rej:"+String((e.reason&&e.reason.message)||e.reason)));
  const oc=HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click=function(){ dl.push({name:this.download||"(none)",href:(this.href||"").slice(0,30)}); return oc.apply(this,arguments); };
  const out={};
  document.getElementById("ask").value="مساجد الزمالك";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  for(let i=0;i<40;i++){ await sleep(1000); if(!document.getElementById("result").hidden||!document.getElementById("state").hidden) break; }
  out.ran=!document.getElementById("result").hidden;
  if(!out.ran){ out.stateErr=document.getElementById("stateBody").textContent.slice(0,120); return JSON.stringify(out); }
  // go to sheet view, full drawer so buttons are visible
  document.querySelector('#viewtabs .vtab[data-view="sheet"]').click();
  document.getElementById("result").dataset.state="full";
  await sleep(500);
  const png=document.getElementById("pngBtn"), pdf=document.getElementById("pdfBtn"), csv=document.getElementById("dlCsv");
  out.before={png:png.textContent.trim(), pdf:pdf.textContent.trim(), pngDisabled:png.disabled, pdfDisabled:pdf.disabled, csvVisible:!!csv.offsetParent};
  csv.click(); await sleep(800);
  out.afterCsv={downloads:dl.slice(), csvText:csv.textContent.trim()};
  png.click();
  for(let i=0;i<30;i++){ await sleep(1000); if(dl.length>out.afterCsv.downloads.length) break; }
  out.afterPng={downloads:dl.slice(), pngText:png.textContent.trim(), pngDisabled:png.disabled};
  pdf.click();
  await sleep(15000);
  out.afterPdf={downloads:dl.slice(), pdfText:pdf.textContent.trim()};
  out.errs=errs;
  return JSON.stringify(out);
})()
