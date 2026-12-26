(async () => {
  const sleep=(ms)=>new Promise(r=>setTimeout(r,ms));
  const out={innerWidth:innerWidth, innerHeight:innerHeight, dpr:devicePixelRatio};
  const r=(el)=>{ if(!el) return null; const b=el.getBoundingClientRect(); const cs=getComputedStyle(el); return {w:Math.round(b.width), h:Math.round(b.height), left:Math.round(b.left), font:cs.fontSize}; };
  out.start=r(document.getElementById("start"));
  out.ask=r(document.getElementById("ask"));
  const res=document.getElementById("result");
  out.resultHiddenBefore=res.hidden;
  // run something to open the drawer
  document.getElementById("ask").value="مساجد المعادي";
  document.getElementById("askform").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
  for(let i=0;i<45;i++){ await sleep(1000); if(!res.hidden||!document.getElementById("state").hidden) break; }
  out.ran=!res.hidden;
  if(out.ran){
    document.getElementById("result").dataset.state="third";
    await sleep(300);
    out.drawer=r(res);
    out.drawerFont=getComputedStyle(res).fontSize;
    out.rq=r(document.getElementById("rq"));
    out.rqText=(document.getElementById("rq")||{}).textContent||"";
    out.dsumText=(document.getElementById("dsum")||{}).textContent||"";
    out.figures=(document.getElementById("figures")||{}).textContent||"";
    const p=document.querySelector("#figures p, #figures div");
    out.figFont=p?getComputedStyle(p).fontSize:null;
  }
  out.media900=matchMedia("(min-width: 900px)").matches;
  out.media640=matchMedia("(max-width: 640px)").matches;
  return JSON.stringify(out);
})()
