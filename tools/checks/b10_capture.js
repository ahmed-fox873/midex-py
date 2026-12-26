const path = require("path");
const base = "/workspace/midex/js";
global.window = global;
global.localStorage = { getItem: () => null, setItem: () => {}, removeItem: () => {} };
for (const f of ["engine.js", "intent.js", "geo.js", "compute.js", "compute2.js", "codegen.js", "codegen2.js"]) {
  require(path.join(base, f));
}
const MX = global.MX;
MX.CORE_PY = require("fs").readFileSync("/workspace/midex/py/core.py", "utf8");
global.MX_CORE_PY = MX.CORE_PY;

// deterministic grid of subjects: clusters around three centres, Maadi box
let seed = 11;
const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
const pts = [];
for (let c = 0; c < 3; c++) {
  const clat = 29.955 + rnd() * 0.015, clon = 31.25 + rnd() * 0.02;
  for (let i = 0; i < 40; i++) pts.push({ id: "p" + c + "_" + i, lat: clat + (rnd() - 0.5) * 0.004, lon: clon + (rnd() - 0.5) * 0.004, tags: {} });
}
const plan = MX.plan("تجمعات الصيدليات في المعادي");
const spec = plan.spec;
spec.family = "hotspot";
spec.cell_m = 250;
spec.place = { name_ar: "المعادي", name_en: "Maadi", display: "المعادي", bbox: [31.245, 29.954, 31.265, 29.9697], bounded: false };
const res = MX.analyze(spec, { anchor: [], subject: pts });
console.log("state:", res.state, "rows:", (res.rows || []).length);
console.log("first rows:", JSON.stringify((res.rows || []).slice(0, 3)));
console.log("figures:", JSON.stringify((res.figures || []).map(f => [f.label, f.value])));
require("fs").writeFileSync("/tmp/hotspot_dump.json", JSON.stringify({
  cell_m: spec.cell_m, bbox: spec.place.bbox, points: pts.map(p => [p.lon, p.lat]),
  rows: res.rows, verify: res.verify
}));
