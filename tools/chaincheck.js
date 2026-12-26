#!/usr/bin/env node
/* بوابة السلسلة: الشاشة والـCSV والـGeoJSON والكود المولَّد يجب أن تتّفق في كل تشغيل.
   تُشغَّل قبل كل بناء: node tools/chaincheck.js — وإن اختلفت، تخرج بغير صفر فلا يُبنى شيء. */
"use strict";
const path = require("path");
const base = path.join(__dirname, "..", "js");
global.window = global;
global.localStorage = { getItem: () => null, setItem: () => {}, removeItem: () => {} };
for (const f of ["engine.js", "intent.js", "geo.js", "compute.js", "compute2.js", "codegen.js", "codegen2.js"]) {
  require(path.join(base, f));
}
const MX = global.MX;
MX.CORE_PY = require("fs").readFileSync(path.join(__dirname, "..", "py", "core.py"), "utf8");
global.MX_CORE_PY = MX.CORE_PY;

const schools = [
  { id: "s1", lat: 29.9602, lon: 31.2569, tags: { name: "مدرسة المعادي ١" } },
  { id: "s2", lat: 29.9628, lon: 31.2601, tags: { name: "مدرسة المعادي ٢" } },
  { id: "s3", lat: 29.9585, lon: 31.2634, tags: { name: "مدرسة المعادي ٣" } },
  { id: "s4", lat: 29.9651, lon: 31.2588, tags: { name: "مدرسة المعادي ٤" } },
  { id: "s5", lat: 29.9573, lon: 31.2599, tags: { name: "مدرسة المعادي ٥" } },
  { id: "s6", lat: 29.9636, lon: 31.2642, tags: { name: "مدرسة المعادي ٦" } },
];
const pharmacies = [
  { id: "p1", lat: 29.9600, lon: 31.2575, tags: { name: "صيدلية أ" } },
  { id: "p2", lat: 29.9630, lon: 31.2606, tags: { name: "صيدلية ب" } },
  { id: "p3", lat: 29.9580, lon: 31.2640, tags: { name: "صيدلية ج" } },
];

const cases = [
  { q: "كثافة المدارس في المعادي", layers: { anchor: [], subject: schools } },
  { q: "عدد الصيدليات داخل 400 متر من كل مدرسة في المعادي", layers: { anchor: schools, subject: pharmacies } },
  { q: "أقرب صيدلية لكل مدرسة في المعادي", layers: { anchor: schools, subject: pharmacies } },
];

let failed = 0;
function check(name, ok, detail) {
  console.log((ok ? "  ✓ " : "  ✗ ") + name + (detail ? "  — " + detail : ""));
  if (!ok) failed++;
}

for (const c of cases) {
  const plan = MX.plan(c.q);
  if (plan.state !== "ready") { check("plan: " + c.q, false, plan.state); continue; }
  const spec = plan.spec;
  spec.place = {
    name_ar: "المعادي", name_en: "Maadi", display: "المعادي",
    bbox: [31.245, 29.954, 31.265, 29.9697], bounded: false,
  };
  const res = MX.analyze(spec, c.layers);
  const code = MX.codegen.arcScript(spec, "fixture");
  const qgis = MX.codegen.qgisScript(spec, "fixture");

  console.log("\n== " + c.q + "  (" + spec.family + ")");
  if (res.state !== "verified") { check("two methods agree", false, res.state); continue; }

  /* 1) الرقم على الشاشة = صفوف الـCSV = معالم الـGeoJSON */
  const csvRows = res.csv_text.trim() ? res.csv_text.trim().split("\n").length - 1 : 0;
  const screenCount = Number(res.figures[0].value);
  const perFeature = ["nearest", "count_within", "coverage", "matrix"].includes(spec.family);
  const nAnchor = c.layers.anchor.length, nSubj = c.layers.subject.length;
  const subjFeat = res.geo.features.filter((f) => f.properties && f.properties.layer === "subject").length;
  const anchFeat = res.geo.features.filter((f) => f.properties && f.properties.layer === "anchor").length;
  if (perFeature) {
    check("screen number == CSV rows == anchor features", screenCount === csvRows && csvRows === anchFeat,
      "screen " + screenCount + " / csv " + csvRows + " / geo " + anchFeat + " / anchors " + nAnchor);
  } else {
    /* عائلة ملخّصة: صف واحد، والرقم الأول هو عدد المعالم نفسها */
    check("screen count == subject features == GeoJSON points", screenCount === nSubj && subjFeat === nSubj && csvRows >= 1,
      "screen " + screenCount + " / subject " + nSubj + " / geo " + subjFeat + " / csv " + csvRows);
  }

  /* 2) كل معلم في الطبقة له تمثيل في الـGeoJSON */
  check("GeoJSON subject features == subject layer", subjFeat === nSubj, subjFeat + " / " + nSubj);

  /* 3) إطار الشاشة = إطار الكود، إلى أربع منازل */
  const bboxPage = spec.place.bbox.map((v) => Number(v).toFixed(4)).join(", ");
  const m = /DEFAULTS\s*=\s*\{[\s\S]*?"bbox"\s*:\s*\[([^\]]+)\]/.exec(code);
  const bboxCode = m ? m[1].split(",").map((s) => Number(parseFloat(s)).toFixed(4)).join(", ") : "—";
  check("page bbox == code bbox", bboxPage === bboxCode, bboxPage + " | " + bboxCode);

  /* 4) العائلة نفسها في الكودين */
  check("family in ArcGIS + QGIS code", code.indexOf('run("' + spec.family + '"') >= 0 && qgis.indexOf('run("' + spec.family + '"') >= 0, spec.family);

  /* 5) الكود ليس تعليقًا فارغًا: دالة حقيقية وحلقة */
  const core = /def run_/ .test(code) && /for /.test(code) && code.split("\n").length > 100;
  check("code carries a real implementation", core, code.split("\n").length + " lines");

  /* 6) المعامل الافتراضي في الكود = المعامل المحسوب */
  const p = MX.META[spec.family].param;
  if (p) {
    const re = new RegExp('"' + p[0] + '"\\s*:\\s*([0-9.]+)');
    const mm = re.exec(code);
    check("parameter in code == parameter used", !!mm && Number(mm[1]) === Number(spec[p[0]]), p[0] + " " + (mm ? mm[1] : "—") + " / " + spec[p[0]]);
  }
}

console.log("\n" + (failed ? "FAILED: " + failed + " check(s)" : "PASSED: every artefact agrees"));
process.exit(failed ? 1 : 0);
