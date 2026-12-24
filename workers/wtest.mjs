const calls = [];
let tokenCalls = 0;

const cacheStore = new Map();
globalThis.caches = {
  default: {
    async match(req) {
      const hit = cacheStore.get(String(req));
      return hit ? new Response(hit, { headers: { "content-type": "image/png" } }) : undefined;
    },
    async put(req, res) {
      cacheStore.set(String(req), await res.arrayBuffer());
    },
  },
};

globalThis.fetch = async (url, init = {}) => {
  calls.push({ url: String(url), init });
  if (String(url).includes("openid-connect/token")) {
    tokenCalls++;
    return new Response(JSON.stringify({ access_token: "TOKEN" + tokenCalls, expires_in: 3600 }), { status: 200, headers: { "content-type": "application/json" } });
  }
  if (String(url).includes("/process/v1")) {
    return new Response(new Uint8Array([137, 80, 78, 71]), { status: 200, headers: { "content-type": "image/png", "x-processingunits-spent": "0.3333" } });
  }
  if (String(url).includes("/statistics/v1")) {
    return new Response(JSON.stringify({ data: [{ outputs: { ndvi: { bands: { B0: { stats: { min: 0.02, max: 0.91, mean: 0.63, stDev: 0.14, sampleCount: 24000, noDataCount: 1000, percentiles: { "50.0": 0.66 } } } } } } }] }), { status: 200, headers: { "content-type": "application/json", "x-processingunits-spent": "0.25" } });
  }
  throw new Error("unexpected fetch " + url);
};

const mod = await import("./midex-cdse-worker.js");
const handler = mod.default.fetch;

const env = { CDSE_CLIENT_ID: "sh-test", CDSE_SECRET: "not-a-real-secret", ALLOWED_ORIGINS: "https://ahmed-fox873.github.io", MAX_MONTHLY: "8000" };
const pending = [];
const ctx = { waitUntil: (p) => { pending.push(p); } };

function req(path, origin = "https://ahmed-fox873.github.io") {
  return new Request("https://w.example" + path, { headers: { Origin: origin } });
}

const ok = [];
const bad = [];
function check(name, cond, extra = "") { (cond ? ok : bad).push(name + (extra ? " :: " + extra : "")); }

let r = await handler(req("/v1/ndvi?bbox=31.40,31.03,31.44,31.06&month=2025-06&size=512"), env, ctx);
check("image 200", r.status === 200, "status " + r.status);
check("content-type png", r.headers.get("content-type") === "image/png");
check("x-cache MISS", r.headers.get("x-cache") === "MISS");
check("cors echoed", r.headers.get("access-control-allow-origin") === "https://ahmed-fox873.github.io");
const body = JSON.parse(calls.find(c => c.url.includes("/process/v1")).init.body);
check("timeRange june", body.input.data[0].dataFilter.timeRange.from === "2025-06-01T00:00:00Z" && body.input.data[0].dataFilter.timeRange.to === "2025-07-01T00:00:00Z");
check("mosaicking leastCC", body.input.data[0].dataFilter.mosaickingOrder === "leastCC");
check("output png + 4 bands", body.output.responses[0].format.type === "image/png" && body.evalscript.includes("bands:4"));
check("evalscript masks dataMask", body.evalscript.includes("s.dataMask===0") && body.evalscript.includes("return [0,0,0,0]"));
check("auth header", calls.find(c => c.url.includes("/process/v1")).init.headers.authorization === "Bearer TOKEN1");

await Promise.all(pending);
r = await handler(req("/v1/ndvi?bbox=31.40,31.03,31.44,31.06&month=2025-06&size=512"), env, ctx);
check("second call is a cache HIT", r.headers.get("x-cache") === "HIT", "got " + r.headers.get("x-cache"));
check("cache hit made no new upstream call", calls.filter(c => c.url.includes("/process/v1")).length === 1);

r = await handler(req("/v1/ndvi?bbox=31.4004,31.0302,31.4401,31.0598&month=2025-06&size=512"), env, ctx);
check("110 m jitter hits the same cache entry", r.headers.get("x-cache") === "HIT", "got " + r.headers.get("x-cache"));

r = await handler(req("/v1/ndvi?bbox=31.40,31.03,31.44,31.06&month=2025-05&size=512"), env, ctx);
check("different month is a MISS", r.headers.get("x-cache") === "MISS");
check("token reused across requests", tokenCalls === 1, "token calls " + tokenCalls);

r = await handler(req("/v1/ndvi-stats?bbox=31.40,31.03,31.44,31.06&month=2025-06&size=512"), env, ctx);
const s = await r.json();
check("stats 200", r.status === 200);
check("stats mean", s.mean === 0.63, JSON.stringify(s));
check("stats coverage", Math.abs(s.coverage - 24000 / 25000) < 1e-9, "coverage " + s.coverage);
check("stats valid/noData", s.validPixels === 24000 && s.noDataPixels === 1000);

for (const [path, why] of [
  ["/v1/ndvi?bbox=31.40,31.03,31.44,31.06&month=2025-13&size=512", "bad month"],
  ["/v1/ndvi?bbox=31.40,31.03,31.44,31.06&month=2025-06&size=4096", "bad size"],
  ["/v1/ndvi?bbox=20,15,32,28&month=2025-06&size=512", "bbox over 50 square degrees"],
  ["/v1/ndvi?bbox=31.44,31.03,31.40,31.06&month=2025-06&size=512", "inverted bbox"],
  ["/v1/ndvi?bbox=31.40,31.03,31.44,31.06&month=2031-06&size=512", "future month"],
]) {
  r = await handler(req(path), env, ctx);
  check("400 on " + why, r.status === 400, "status " + r.status);
}

r = await handler(req("/v1/ndvi?bbox=31.40,31.03,31.44,31.06&month=2025-06&size=512", "https://evil.example"), env, ctx);
check("no CORS header for a foreign origin", r.headers.get("access-control-allow-origin") === null);

const kv = { m: new Map([["cdse:" + new Date().toISOString().slice(0, 7), "8000"]]), async get(k) { return this.m.get(k) ?? null; }, async put(k, v) { this.m.set(k, v); } };
r = await handler(req("/v1/ndvi?bbox=31.40,31.03,31.44,31.06&month=2024-01&size=512"), { ...env, BUDGET: kv }, ctx);
check("503 when the monthly guard is reached", r.status === 503, "status " + r.status);


// 10 governorate geometry: Giza is 4.6 x 2.6 degrees and must be allowed
r = await handler(req("/v1/ndvi?bbox=27.311,27.738,31.906,30.34&month=2025-06&size=512"), env, ctx);
check("a whole governorate is accepted", r.status === 200, "status " + r.status);
check("image reports its own ground resolution", Number(r.headers.get("x-pixel-metres")) > 500, "x-pixel-metres " + r.headers.get("x-pixel-metres"));
const giza = JSON.parse(calls.filter(c => c.url.includes("/process/v1")).pop().init.body);
check("governorate keeps its shape", giza.output.width === 512 && giza.output.height === 290, JSON.stringify(giza.output));
const gizaStats = await handler(req("/v1/ndvi-stats?bbox=27.311,27.738,31.906,30.34&month=2025-06&size=512"), env, ctx);
const gs = JSON.parse(calls.filter(c => c.url.includes("/statistics/v1")).pop().init.body);
/* الوحدة: **درجات** (لا أمتار) لأن bounds تُرسل بـCRS84 — أي إحداثيات جغرافية.
   الثابت: 1500 — سقف Sentinel Hub لعدد البكسلات على الضلع الأطول لـS2L2A
   (pixel size ≤ 1500 m عند 10 م/بكسل… السقف يمنع تجاوز الحجم المسموح).
   فـresx = مدى الإطار بالدرجات ÷ 1500، وأرضية 0.00009° (~10 م).
   الاختبار يقيس الصيغة والثابت، لا رقمًا سحريًا من وحدة قديمة.
   إن غُيّرت الوحدة أو السقف، يُغيَّر هذا السطر ومعه سببه — لا الرقم وحده. */
const gspan = Math.max(31.906 - 27.311, 30.34 - 27.738);
const gres = Number((gspan / 1500).toFixed(8));
check("statistics grid is coarsened for a governorate", gs.aggregation.resx === gres && gs.aggregation.resy === gres, "resx " + gs.aggregation.resx + " expected " + gres);
check("stats grid stays inside the S2L2A pixel cap", gspan / gs.aggregation.resx <= 1501, "pixels on the long edge " + (gspan / gs.aggregation.resx).toFixed(1));
check("stats carry pixelMetres", (await gizaStats.json()).pixelMetres > 500);
check("dims: cairo", JSON.stringify(mod.dims([31.22,29.748,31.909,30.321],512)) === '{"width":512,"height":426}');

r = await handler(new Request("https://w.example/v1/ndvi", { method: "OPTIONS", headers: { Origin: "https://ahmed-fox873.github.io" } }), env, ctx);
check("preflight 204", r.status === 204);

const puImg = await handler(req("/v1/ndvi?bbox=30.1,30.1,30.2,30.2&month=2024-02&size=256"), env, ctx);
check("image carries its PU cost", puImg.headers.get("x-processing-units") === "0.3333", "got " + puImg.headers.get("x-processing-units"));
const puStats = await handler(req("/v1/ndvi-stats?bbox=30.1,30.1,30.2,30.2&month=2024-02&size=256"), env, ctx);
const puJson = await puStats.json();
check("stats carry processingUnits", puJson.processingUnits === 0.25, "got " + puJson.processingUnits);
check("stats header carries PU cost", puStats.headers.get("x-processing-units") === "0.25");

console.log("PASS " + ok.length);
ok.forEach(n => console.log("  ok  " + n));
if (bad.length) { console.log("FAIL " + bad.length); bad.forEach(n => console.log("  XX  " + n)); process.exitCode = 1; }
