(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const out={};
  const realFetch=window.fetch;
  const urls=[]; window.fetch=function(u,o){ const s=String(u); urls.push(s.slice(0,140)); if(/overpass/.test(s)) return Promise.reject(new Error("forced overpass failure")); return realFetch.apply(this,arguments); };
  document.getElementById("ask").value="مساجد الزمالك";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  for(let i=0;i<70;i++){ await sleep(1000); if(!document.getElementById("result").hidden||!document.getElementById("state").hidden) break; }
  out.ok=!document.getElementById("result").hidden;
  out.steps=Array.from(document.querySelectorAll("#steps li")).map(l=>l.querySelector(".lbl").textContent);
  out.meta=(document.getElementById("rmeta")||{}).textContent||"";
  out.state=(document.getElementById("state").hidden?"":document.getElementById("stateBody").textContent.slice(0,160));
out.tries=(document.getElementById("stateTries")||{}).textContent||"";
out.urls=urls.slice(-6);
  out.figures=(document.getElementById("figures")||{}).textContent||"";
  window.fetch=realFetch;
  return JSON.stringify(out);
})()
