(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const q = document.getElementById("ask");
  q.value = "كل التحليلات المكانية لمدارس محافظة الجيزة";
  document.getElementById("askform").dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
  let rows = [];
  for (let i = 0; i < 100; i++) {
    await sleep(1000);
    const lis = Array.from(document.querySelectorAll("#batchList li"));
    if (lis.length && !lis.some((l) => l.className === "pending")) { rows = lis.map((l) => ({ cls: l.className, name: l.querySelector(".bname").textContent, state: l.querySelector(".bstate").textContent })); break; }
    if (!document.getElementById("state").hidden) { rows = [{ cls: "error", name: document.getElementById("stateTitle").textContent, state: document.getElementById("stateBody").textContent }]; break; }
  }
  const sub = document.getElementById("batchSub").textContent;
  const title = document.getElementById("batchTitle").textContent;
  let zipInfo = null;
  if (window.MX_LAST_BATCH) {
    const files = MX.batch.bundle(MX_LAST_BATCH.spec, MX_LAST_BATCH.rows, { source: "OpenStreetMap via Overpass API" });
    const z = MX.batch.zip(files, new Date());
    const buf = new Uint8Array(await z.blob.arrayBuffer());
    let s = ""; for (let i = 0; i < buf.length; i++) s += String.fromCharCode(buf[i]);
    zipInfo = { entries: z.entries, bytes: z.blob.size, names: files.map((f) => f.name).slice(0,6) };
  }
  return JSON.stringify({ title, sub, rows, zipInfo });
})()
