(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const out={};
  async function runOnce(q){
    document.getElementById("ask").value=q;
    document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
    for(let i=0;i<45;i++){ await sleep(1000); if(!document.getElementById("result").hidden||!document.getElementById("state").hidden) break; }
    const ok=!document.getElementById("result").hidden;
    return { ok, steps:Array.from(document.querySelectorAll("#steps li")).map(l=>l.querySelector(".lbl").textContent),
      meta:(document.getElementById("rmeta")||{}).textContent||"", state:(document.getElementById("state").hidden?"":document.getElementById("stateBody").textContent.slice(0,80)) };
  }
  out.first = await runOnce("مساجد الزمالك");
  if(!out.first.ok) return JSON.stringify(out);
  // now break every Overpass host and run again
  const realFetch = window.fetch;
  window.fetch = function(u, o){ const s=String(u); if(/overpass|api\.openstreetmap\.org/.test(s)) return Promise.reject(new Error("forced failure")); return realFetch.apply(this, arguments); };
  document.getElementById("newBtn").click();
  await sleep(300);
  out.second = await runOnce("مساجد الزمالك");
  window.fetch = realFetch;
  return JSON.stringify(out);
})()
