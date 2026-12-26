(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  document.getElementById("ask").value="مساجد الزمالك";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  for(let i=0;i<40;i++){ await sleep(1000); if(!document.getElementById("result").hidden||!document.getElementById("state").hidden) break; }
  if(document.getElementById("result").hidden) return JSON.stringify({ran:false, err:document.getElementById("stateBody").textContent.slice(0,100)});
  document.querySelector('#viewtabs .vtab[data-view="sheet"]').click();
  document.getElementById("result").dataset.state="full";
  await sleep(400);
  document.getElementById("pngBtn").click();
  for(let i=0;i<25;i++){ await sleep(1000); const t=document.getElementById("pngBtn").textContent.trim(); if(/نزل|Downloaded/.test(t)) break; }
  return JSON.stringify({ran:true, png:document.getElementById("pngBtn").textContent.trim()});
})()
