(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const q = document.getElementById("ask");
  q.value = "كل التحليلات المكانية لمدارس المعادي";
  document.getElementById("askform").dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
  const log = [];
  for (let i = 0; i < 18; i++) {
    await sleep(5000);
    const steps = Array.from(document.querySelectorAll("#steps li")).map((l) => l.className + ":" + l.querySelector(".lbl").textContent);
    const rows = Array.from(document.querySelectorAll("#batchList li")).map((l) => l.className + ":" + l.querySelector(".bstate").textContent.slice(0, 60));
    const st = (document.getElementById("state").hidden ? "" : "STATE:" + document.getElementById("stateTitle").textContent) + (document.getElementById("question").hidden ? "" : " Q:" + document.getElementById("question").textContent.slice(0,80));
    log.push({ t: (i + 1) * 5, steps, rows, st });
    if (document.getElementById("batchSub").textContent) break;
  }
  return JSON.stringify({ log, sub: document.getElementById("batchSub").textContent });
})()
