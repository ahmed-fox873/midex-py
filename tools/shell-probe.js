(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const errs=[]; window.addEventListener("error",(e)=>errs.push(String(e.message)));
  document.getElementById("ask").value="مساجد المعادي";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  for (let i=0;i<40;i++){ await sleep(1000); if(!document.getElementById("result").hidden) break; if(!document.getElementById("state").hidden) break; }
  const mapEl=document.getElementById("map");
  const r=mapEl.getBoundingClientRect();
  return JSON.stringify({resultShown:!document.getElementById("result").hidden,
    state:document.getElementById("state").hidden?"":document.getElementById("stateTitle").textContent,
    mapBox:[Math.round(r.width),Math.round(r.height)], win:[innerWidth,innerHeight],
    rows:document.querySelectorAll("#rowstable tr").length, errs});
})()
