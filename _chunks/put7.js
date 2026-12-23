const T=window.__tok; const OWNER="ahmed-fox873", REPO="midex-py";
const files=[["index.html",window.__g1+window.__g2+window.__g3+window.__g4+window.__g5,"c244c90889da12d569fc0b398bc9e96a69f20189da2d3fc7b127fa886c9858ee"],];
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
const msg="v80325f5f: the layout editor, and the format readers fixed, and the planner that actually ships\n\n- plural request: seven rows covering the eight analyses, per-row state, reason and download, one zip for all, batch-summary.csv/json\n- a batch read older than 24 hours refuses all seven by name and time\n- the shipped planner (intent.js) now matches through an Arabic stem: conjunctions, prepositions and the article are stripped for matching only, so \u00ab\u0644\u0645\u062f\u0627\u0631\u0633\u00bb is \u00ab\u0645\u062f\u0627\u0631\u0633\u00bb\n- a handler's own refusal passes through with its reason instead of a JS error\n- mean centre compares the two centre coordinates at 1e-5 deg, not 1e-6\n- no place extent means no figure, instead of a default map of London\n- basemap language follows the sheet language: styles/bright-en.json added, Arabic stays the default\n- nearest neighbour index: the grid index now expands rings until the found distance beats the next ring, and falls back to brute force per point; 40 random sets, 0 disagreements (was 4 in 25, up to 1762 m and Infinity)\n\n- every control that made him choose is gone: the analysis dropdown, the parameter input and its recalculate button, the basemap buttons, and the three upload-role buttons (the role is inferred from the file: a polygon is a boundary, points are features)\n- a question is one sentence in the request area, never a list of buttons\n- the map names its basemap and follows the sheet language\n\n- the map fills the viewport and the request box floats on it; the page opens on the world at z2, not on Egypt\n- sheet, layout and code open as a drawer over the map in three heights (one line, a third, full), draggable and tappable; the box stays one line above it\n- the code drawer shows the real generated script: midex_density_arcgis.py, 685 lines, copy and download\n\n- FIX: a click listener bound to the removed #bases element threw at boot and killed every binding after it, so CSV, GeoJSON, PNG, PDF and the code download did nothing. Guarded, and verified: midex_density.csv, midex-map-density.png (6.5 MB) and midex-map-density.pdf all download\n\n- layout tab is an editor: the map frame draws the live basemap at the export extent and the north arrow and scale bar are dragged over it; the export uses the position (pixel diff 4862, centre dark pixels 0 to 400)\n- shapefile: dv.getDouble is not a function in any browser (getFloat64 is) so every .zip was refused; .zip also never reached the reader. Both fixed, verified: maadi2.zip reads as 40.3 km2 with the DBF name, a zip with no .dbf is refused by name, and a KML with a hole and a MultiGeometry takes the largest and names it\n- drawer 25vh on a phone, code tabs fit 344, the count prints once, three more Overpass mirrors, a stale read is reused and its age printed\n- chaincheck PASS";
const rcm=await api(`/repos/${OWNER}/${REPO}/git/commits`,{method:"POST",body:JSON.stringify({message:msg,tree:tj.sha,parents:[baseCommit]})});
const cm=await rcm.json(); if(!rcm.ok) return JSON.stringify({stage:"commit",status:rcm.status,msg:cm.message,out});
out.commit=cm.sha;
const ru=await api(`/repos/${OWNER}/${REPO}/git/refs/heads/main`,{method:"PATCH",body:JSON.stringify({sha:cm.sha,force:false})});
const uj=await ru.json(); out.ref_status=ru.status; out.ref_sha=uj.object&&uj.object.sha;
return JSON.stringify(out);
