(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const errs=[]; window.addEventListener("error",(e)=>errs.push(String(e.message)));
  document.getElementById("ask").value="مساجد الزمالك";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  for (let i=0;i<45;i++){ await sleep(1000); if(!document.getElementById("result").hidden) break; if(!document.getElementById("state").hidden) break; }
  await sleep(1500);
  const out={errs};
  out.resultShown=!document.getElementById("result").hidden;
  out.state=document.getElementById("state").hidden?"":document.getElementById("stateTitle").textContent;
  out.summary=(document.getElementById("dsum")||{}).textContent||"";
  out.drawerState=document.getElementById("result").dataset.state;
  out.codeLen=(document.getElementById("code")||{}).textContent.length||0;
  out.views=Array.from(document.querySelectorAll("#viewtabs .vtab")).map(b=>b.dataset.view+":"+b.getAttribute("aria-selected"));
  out.startVisible=!document.getElementById("start").hidden;
  out.startCompact=document.getElementById("start").className;
  return JSON.stringify(out);
})()
