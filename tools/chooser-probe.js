(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const controls = {
    selects: document.querySelectorAll("select").length,
    optionButtons: document.querySelectorAll(".opt, [data-base], [data-fill], [data-role]").length,
    roleButtons: ["roleAnchor","roleSubject","roleClear"].filter(id=>document.getElementById(id)).length,
    familySel: !!document.getElementById("familySel"),
    recalc: !!document.getElementById("recalcBtn"),
    fileInputs: document.querySelectorAll('input[type=file]').length,
    textareas: document.querySelectorAll("textarea").length,
    tabs: document.querySelectorAll("#tabs .tab").length,
    exampleChips: document.querySelectorAll(".ex").length,
    langButtons: document.querySelectorAll("#lang-ar,#lang-en").length,
  };
  const errs=[];
  window.addEventListener("error",(e)=>errs.push(String(e.message)));
  const q=document.getElementById("ask");
  q.value="مساجد المعادي";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  await sleep(12000);
  const steps=Array.from(document.querySelectorAll("#steps li")).map(l=>l.className+":"+l.querySelector(".lbl").textContent);
  const st=document.getElementById("state").hidden?"":document.getElementById("stateTitle").textContent+" | "+document.getElementById("stateBody").textContent.slice(0,90);
  return JSON.stringify({controls, steps, st, errs});
})()
