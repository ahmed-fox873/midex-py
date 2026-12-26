(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const inp=document.getElementById("file");
  const res=await fetch("/_test/points.geojson");
  const f=new File([await res.text()],"points.geojson",{type:"application/geo+json"});
  const dt=new DataTransfer(); dt.items.add(f); inp.files=dt.files; inp.dispatchEvent(new Event("change",{bubbles:true}));
  await sleep(1000);
  document.getElementById("ask").value="مساجد المعادي";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  for(let i=0;i<50;i++){ await sleep(1000); if(!document.getElementById("result").hidden) break; }
  document.querySelector('#viewtabs .vtab[data-view="code"]').click();
  document.getElementById("result").dataset.state="full";
  await sleep(600);
  const tabs=Array.from(document.querySelectorAll("#tabs .tab")).map(b=>{const r=b.getBoundingClientRect(); return {t:b.textContent, right:Math.round(r.right)};});
  return JSON.stringify({tabs, win:innerWidth});
})()
