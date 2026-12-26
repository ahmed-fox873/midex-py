(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const log = [];
  const dl = [];
  const origClick = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () { dl.push({ name: this.download || "(no name)", href: (this.href || "").slice(0, 24) }); return origClick.apply(this, arguments); };
  const errs = [];
  window.addEventListener("error", (e) => errs.push(String(e.message)));
  window.addEventListener("unhandledrejection", (e) => errs.push("rej:" + String((e.reason && e.reason.message) || e.reason)));
  function snap() { return document.body.innerHTML.length + "|" + document.querySelectorAll("[hidden]").length; }
  async function press(sel, label) {
    const el = document.querySelector(sel);
    if (!el) { log.push({ label, found: false }); return; }
    const before = snap(); const d0 = dl.length; const e0 = errs.length;
    try { el.click(); } catch (e) { errs.push("throw:" + label + ":" + e.message); }
    await sleep(700);
    log.push({ label, found: true, domChanged: snap() !== before, downloads: dl.slice(d0).map((d) => d.name), newErrors: errs.slice(e0) });
  }
  // start page
  await press("#lang-en", "lang-en"); await press("#lang-ar", "lang-ar");
  document.getElementById("ask").value = "مساجد الزمالك";
  await press("#go", "create");
  for (let i = 0; i < 45; i++) { await sleep(1000); if (!document.getElementById("result").hidden || !document.getElementById("state").hidden) break; }
  const ran = !document.getElementById("result").hidden;
  if (ran) {
    for (const t of ["map", "sheet", "layout", "code"]) await press('#viewtabs .vtab[data-view="' + t + '"]', "tab-" + t);
    await press("#handle", "drawer-handle");
    await press("#pngBtn", "download-png"); await sleep(2500);
    await press("#pdfBtn", "download-pdf"); await sleep(2500);
    await press("#dlCsv", "download-csv");
    await press("#dlGeo", "download-geojson");
    await press("#copyBtn", "copy-code");
    await press("#dlBtn", "download-code");
    for (const c of ["qgis", "pyt", "qgisalg", "arc"]) await press('#tabs .tab[data-target="' + c + '"]', "code-" + c);
    await press("#newBtn", "new-run");
  }
  return JSON.stringify({ ran, log, downloads: dl.length, errs });
})()
