const T=window.__tok; const OWNER="ahmed-fox873", REPO="midex-py";
const files=[["index.html",window.__b64,"d402159c175ce8774e0d8a6dedc07e620d415b6f4186458258e8ddfd78a82de3"]];
function bb(s){const bin=atob(s);const u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);return u;}
async function sha(u){const h=await crypto.subtle.digest("SHA-256",u);return Array.from(new Uint8Array(h)).map(b=>b.toString(16).padStart(2,"0")).join("");}
const api=(p,o={})=>fetch("https://api.github.com"+p,{...o,headers:{Authorization:"Bearer "+T,Accept:"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","Content-Type":"application/json",...(o.headers||{})}});
const out={verify:{}};
for(const [n,b64,want] of files){const u=bb(b64);const g=await sha(u);out.verify[n]={len:u.length,sha:g,ok:g===want};}
if(!Object.values(out.verify).every(v=>v.ok)) return JSON.stringify({stage:"verify",out});
const tree=[];
for(const [n,b64] of files){
  const r=await api(`/repos/${OWNER}/${REPO}/git/blobs`,{method:"POST",body:JSON.stringify({content:b64,encoding:"base64"})});
  const j=await r.json();
  if(!r.ok) return JSON.stringify({stage:"blob",name:n,status:r.status,msg:j.message,out});
  tree.push({path:n,mode:"100644",type:"blob",sha:j.sha}); out["blob_"+n]=j.sha;
}
const rr=await api(`/repos/${OWNER}/${REPO}/git/ref/heads/main`);
if(!rr.ok) return JSON.stringify({stage:"ref",status:rr.status,out});
const ref=await rr.json(); const baseCommit=ref.object.sha; out.base_commit=baseCommit;
const rc=await api(`/repos/${OWNER}/${REPO}/git/commits/${baseCommit}`); const base=await rc.json(); out.base_tree=base.tree.sha;
const rt=await api(`/repos/${OWNER}/${REPO}/git/trees`,{method:"POST",body:JSON.stringify({base_tree:base.tree.sha,tree})});
const tj=await rt.json(); if(!rt.ok) return JSON.stringify({stage:"tree",status:rt.status,msg:tj.message,out});
const msg="vdc7dfdaa: sheet elements at print size\n\n- scale bar on the main frame: 45 mm long, 2.5 mm bar, 8 pt numbers\n- north arrow: 18 mm circle with the Arabic letter\n- DMS coordinates on all four sides with the Arabic hemisphere letter, 8 pt\n- top edge labels no longer collide with the title strip\n- chaincheck PASS";
const rcm=await api(`/repos/${OWNER}/${REPO}/git/commits`,{method:"POST",body:JSON.stringify({message:msg,tree:tj.sha,parents:[baseCommit]})});
const cm=await rcm.json(); if(!rcm.ok) return JSON.stringify({stage:"commit",status:rcm.status,msg:cm.message,out});
out.commit=cm.sha;
const ru=await api(`/repos/${OWNER}/${REPO}/git/refs/heads/main`,{method:"PATCH",body:JSON.stringify({sha:cm.sha,force:false})});
const uj=await ru.json(); out.ref_status=ru.status; out.ref_sha=uj.object&&uj.object.sha;
return JSON.stringify(out);
