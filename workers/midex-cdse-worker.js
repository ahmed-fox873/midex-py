// Midex Py: Copernicus Sentinel Hub proxy for a static page.
// Deploy as a Cloudflare Worker. Secrets: CDSE_SECRET (Secret), CDSE_CLIENT_ID (Variable).
// The client secret never leaves this Worker. The browser only ever sees PNG bytes or JSON.

const TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token";
const PROCESS_URL = "https://sh.dataspace.copernicus.eu/process/v1";
const STATS_URL = "https://sh.dataspace.copernicus.eu/statistics/v1";

// Fixed server-side. The client may not send its own evalscript.
const ES_IMAGE = `//VERSION=3
function setup(){return{input:["B04","B08","SCL","dataMask"],output:{id:"default",bands:4,sampleType:"UINT8"}}}
function evaluatePixel(s){
  if (s.dataMask===0) return [0,0,0,0];
  var scl=s.SCL;
  if (scl===1||scl===3||scl===8||scl===9||scl===10) return [0,0,0,0];
  var d=s.B08+s.B04;
  var n=d>0?(s.B08-s.B04)/d:0;
  var r,g,b;
  if(n<0){r=0.75;g=0.75;b=0.75}
  else if(n<0.1){r=0.85;g=0.80;b=0.62}
  else if(n<0.2){r=0.80;g=0.78;b=0.51}
  else if(n<0.3){r=0.69;g=0.76;b=0.38}
  else if(n<0.4){r=0.57;g=0.75;b=0.32}
  else if(n<0.5){r=0.44;g=0.64;b=0.25}
  else if(n<0.6){r=0.31;g=0.54;b=0.18}
  else if(n<0.7){r=0.19;g=0.43;b=0.11}
  else{r=0.06;g=0.33;b=0.04}
  return [r*255,g*255,b*255,255];
}`;

const ES_STATS = `//VERSION=3
function setup(){return{input:["B04","B08","SCL","dataMask"],output:[{id:"ndvi",bands:1,sampleType:"FLOAT32"},{id:"dataMask",bands:1}]}}
function evaluatePixel(s){
  var scl=s.SCL;
  var cloud=(scl===1||scl===3||scl===8||scl===9||scl===10)?1:0;
  var d=s.B08+s.B04;
  var n=d>0?(s.B08-s.B04)/d:0;
  return {ndvi:[n], dataMask:[cloud===1?0:s.dataMask]};
}`;

let tokenCache = { token: null, exp: 0 };

async function getToken(env) {
  const now = Date.now();
  if (tokenCache.token && tokenCache.exp - now > 300000) return tokenCache.token;
  const body = new URLSearchParams({
    grant_type: "client_credentials",
    client_id: env.CDSE_CLIENT_ID,
    client_secret: env.CDSE_SECRET,
  });
  const r = await fetch(TOKEN_URL, {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body,
  });
  if (!r.ok) {
    const t = await r.text();
    throw new HttpError(502, "token " + r.status + " " + t.slice(0, 200));
  }
  const j = await r.json();
  tokenCache = { token: j.access_token, exp: now + (j.expires_in || 3600) * 1000 };
  return tokenCache.token;
}

class HttpError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

// ---- request canonicalisation: this is what makes caching possible ----
export function parseQuery(q) {
  const month = (q.get("month") || "").trim();
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(month)) throw new HttpError(400, "month must be YYYY-MM");
  if (month < "2015-07") throw new HttpError(400, "Sentinel-2 L2A starts July 2015");
  if (month > new Date().toISOString().slice(0, 7)) throw new HttpError(400, "month is in the future");

  const size = parseInt(q.get("size") || "512", 10);
  if (![256, 512, 1024].includes(size)) throw new HttpError(400, "size must be 256, 512 or 1024");

  const raw = (q.get("bbox") || "").split(",").map(Number);
  if (raw.length !== 4 || raw.some((v) => !Number.isFinite(v))) throw new HttpError(400, "bbox must be w,s,e,n");
  const [w, s, e, n] = raw.map((v) => Math.round(v * 1000) / 1000); // ~110 m: two taps on the same field share a cache entry
  if (!(w < e && s < n)) throw new HttpError(400, "bbox corners are inverted");
  if (Math.abs(w) > 180 || Math.abs(e) > 180 || Math.abs(s) > 90 || Math.abs(n) > 90) throw new HttpError(400, "bbox out of range");
  // A whole governorate is up to about 7.7 x 5.7 degrees (New Valley), so the cap is on area, not on a side.
  if ((e - w) * (n - s) > 50) throw new HttpError(400, "bbox covers more than 50 square degrees");
  return { month, size, bbox: [w, s, e, n] };
}

// Long edge = size, short edge follows the bbox shape, so a wide governorate is not squashed into a square.
export function dims(bbox, longEdge) {
  const [w, s, e, n] = bbox;
  const aspect = (e - w) / (n - s);
  let width, height;
  if (aspect >= 1) { width = longEdge; height = Math.max(64, Math.round(longEdge / aspect)); }
  else { height = longEdge; width = Math.max(64, Math.round(longEdge * aspect)); }
  return { width, height };
}

// What one output pixel actually covers, so the page can print it instead of implying 10 m everywhere.
export function pixelMetres(bbox, width, height) {
  const [w, s, e, n] = bbox;
  const midLat = ((s + n) / 2) * Math.PI / 180;
  const mx = ((e - w) * 111320 * Math.cos(midLat)) / width;
  const my = ((n - s) * 110540) / height;
  return Math.round(Math.max(mx, my));
}

// Statistics do not need 10 m: a governorate at 10 m is over a billion pixels and the API refuses it.
// resx/resy are in the bounds CRS, which here is degrees, NOT metres. Passing metres made the
// first real call fail with "Pixel size of 66344.68 meters per pixel exceeds the limit 1500.00".
export function statsRes(bbox) {
  const [w, s, e, n] = bbox;
  const span = Math.max(e - w, n - s);        // degrees
  const deg = Math.max(0.00009, span / 1500); // floor ~10 m, and at most ~1,500 px on the long edge
  return Number(deg.toFixed(8));
}

export function monthRange(month) {
  const [y, m] = month.split("-").map(Number);
  const from = `${month}-01T00:00:00Z`;
  const ny = m === 12 ? y + 1 : y;
  const nm = m === 12 ? 1 : m + 1;
  const to = `${ny}-${String(nm).padStart(2, "0")}-01T00:00:00Z`;
  return { from, to };
}

export function geometry(bbox) {
  const [w, s, e, n] = bbox;
  return { type: "Polygon", coordinates: [[[w, s], [e, s], [e, n], [w, n], [w, s]]] };
}

function processBody(q) {
  const { from, to } = monthRange(q.month);
  return {
    input: {
      bounds: { properties: { crs: "http://www.opengis.net/def/crs/OGC/1.3/CRS84" }, geometry: geometry(q.bbox) },
      data: [{ type: "sentinel-2-l2a", dataFilter: { timeRange: { from, to }, mosaickingOrder: "leastCC" } }],
    },
    output: {
      ...dims(q.bbox, q.size),
      responses: [{ identifier: "default", format: { type: "image/png" } }],
    },
    evalscript: ES_IMAGE,
  };
}

function statsBody(q) {
  const { from, to } = monthRange(q.month);
  return {
    input: {
      bounds: { properties: { crs: "http://www.opengis.net/def/crs/OGC/1.3/CRS84" }, geometry: geometry(q.bbox) },
      data: [{ type: "sentinel-2-l2a", dataFilter: { timeRange: { from, to }, mosaickingOrder: "leastCC" } }],
    },
    aggregation: {
      timeRange: { from, to },
      aggregationInterval: { of: "P1M" },
      evalscript: ES_STATS,
      resx: statsRes(q.bbox), resy: statsRes(q.bbox),
    },
    calculations: { ndvi: { statistics: { default: { percentiles: { k: [10, 50, 90] } } } } },
  };
}

export function cacheKey(kind, q) {
  return `https://midex-cdse.cache/${kind}/${q.bbox.join(",")}/${q.month}/${q.size}`;
}

async function budgetLeft(env) {
  if (!env.BUDGET) return true; // no KV bound: skip the counter rather than fail
  const m = new Date().toISOString().slice(0, 7);
  const used = parseInt((await env.BUDGET.get("cdse:" + m)) || "0", 10);
  const pu = parseFloat((await env.BUDGET.get("pu:" + m)) || "0");
  return used < parseInt(env.MAX_MONTHLY || "8000", 10) && pu < parseInt(env.MAX_PU || "9000", 10);
}

async function budgetSpend(env, pu) {
  if (!env.BUDGET) return;
  // KV allows one write per second to the same key and returns 429 beyond that, and the
  // upstream call has already been paid for by the time we get here. Counting is
  // best-effort: losing a count is better than turning a good image into a 500.
  try {
    const m = new Date().toISOString().slice(0, 7);
    const used = parseInt((await env.BUDGET.get("cdse:" + m)) || "0", 10);
    await env.BUDGET.put("cdse:" + m, String(used + 1), { expirationTtl: 40 * 24 * 3600 });
    if (pu > 0) {
      const spent = parseFloat((await env.BUDGET.get("pu:" + m)) || "0");
      await env.BUDGET.put("pu:" + m, String(spent + pu), { expirationTtl: 40 * 24 * 3600 });
    }
  } catch (e) {
    // swallow: the response matters, the counter does not
  }
}

// Sentinel Hub reports what a request cost in this header. Reading it is how the
// free quota stops being a guess: the first real call tells us the real number.
export function puSpent(upstream) {
  const raw = upstream.headers.get("x-processingunits-spent") || upstream.headers.get("X-ProcessingUnits-Spent");
  const v = parseFloat(raw);
  return Number.isFinite(v) ? v : 0;
}

const DEFAULT_ORIGINS = "https://ahmed-fox873.github.io";

function corsHeaders(env, request) {
  const origin = request.headers.get("Origin") || "";
  const allowed = (env.ALLOWED_ORIGINS || DEFAULT_ORIGINS).split(",").map((s) => s.trim()).filter(Boolean);
  const ok = allowed.length === 0 || allowed.includes(origin);
  return ok && origin ? { "access-control-allow-origin": origin, vary: "Origin" } : {};
}

export default {
  async fetch(request, env, ctx) {
    const cors = corsHeaders(env, request);
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: { ...cors, "access-control-allow-methods": "GET, OPTIONS", "access-control-allow-headers": "content-type", "access-control-max-age": "86400" } });
    }
    if (request.method !== "GET") return new Response("method not allowed", { status: 405, headers: cors });

    const url = new URL(request.url);
    const kind = url.pathname.startsWith("/v1/ndvi-stats") ? "stats" : url.pathname === "/v1/ndvi" ? "image" : null;

    // Health check. Without it a missing or misnamed KV binding looks exactly like a working one.
    if (url.pathname === "/v1/status") {
      const m = new Date().toISOString().slice(0, 7);
      const body = {
        ok: true,
        version: "2026-12-24",
        budgetBound: Boolean(env.BUDGET),
        requestsThisMonth: env.BUDGET ? parseInt((await env.BUDGET.get("cdse:" + m)) || "0", 10) : null,
        puThisMonth: env.BUDGET ? parseFloat((await env.BUDGET.get("pu:" + m)) || "0") : null,
        maxMonthly: parseInt(env.MAX_MONTHLY || "8000", 10),
        maxPu: parseInt(env.MAX_PU || "9000", 10),
      };
      return new Response(JSON.stringify(body), { status: 200, headers: { ...cors, "content-type": "application/json", "cache-control": "no-store" } });
    }

    if (!kind) return new Response("not found", { status: 404, headers: cors });

    let q;
    try {
      q = parseQuery(url.searchParams);
    } catch (e) {
      return new Response(JSON.stringify({ error: e.message }), { status: e.status || 400, headers: { ...cors, "content-type": "application/json" } });
    }

    const key = cacheKey(kind, q);
    const cache = typeof caches !== "undefined" ? caches.default : null;
    const cacheable = q.month < new Date().toISOString().slice(0, 7); // a closed month never changes

    if (cache && cacheable) {
      const hit = await cache.match(key);
      if (hit) {
        const h = new Headers(hit.headers);
        h.set("x-cache", "HIT");
        for (const [k, v] of Object.entries(cors)) h.set(k, v);
        return new Response(hit.body, { status: 200, headers: h });
      }
    }

    if (!(await budgetLeft(env))) {
      return new Response(JSON.stringify({ error: "monthly Copernicus quota guard reached" }), { status: 503, headers: { ...cors, "content-type": "application/json" } });
    }

    let token;
    try {
      token = await getToken(env);
    } catch (e) {
      return new Response(JSON.stringify({ error: e.message }), { status: e.status || 502, headers: { ...cors, "content-type": "application/json" } });
    }

    const isStats = kind === "stats";
    const upstream = await fetch(isStats ? STATS_URL : PROCESS_URL, {
      method: "POST",
      headers: { "content-type": "application/json", authorization: "Bearer " + token, accept: isStats ? "application/json" : "image/png" },
      body: JSON.stringify(isStats ? statsBody(q) : processBody(q)),
    });
    const pu = puSpent(upstream);
    await budgetSpend(env, pu);

    if (!upstream.ok) {
      const t = await upstream.text();
      return new Response(JSON.stringify({ error: "sentinel-hub " + upstream.status, detail: t.slice(0, 400) }), { status: upstream.status === 401 ? 502 : upstream.status, headers: { ...cors, "content-type": "application/json" } });
    }

    if (isStats) {
      const j = await upstream.json();
      const b = j?.data?.[0]?.outputs?.ndvi?.bands?.B0;
      const st = b?.stats || {};
      const valid = st.sampleCount ?? 0;
      const nodata = st.noDataCount ?? 0;
      const dm = dims(q.bbox, q.size);
      const out = {
        month: q.month,
        bbox: q.bbox,
        mean: st.mean ?? null,
        min: st.min ?? null,
        max: st.max ?? null,
        stdev: st.stDev ?? null,
        percentiles: st.percentiles ?? null,
        validPixels: valid,
        noDataPixels: nodata,
        coverage: valid + nodata > 0 ? valid / (valid + nodata) : 0,
        pixelMetres: pixelMetres(q.bbox, dm.width, dm.height),
        processingUnits: pu,
      };
      return new Response(JSON.stringify(out), { status: 200, headers: { ...cors, "content-type": "application/json", "cache-control": cacheable ? "public, max-age=86400" : "no-store", "x-processing-units": String(pu) } });
    }

    const body = await upstream.arrayBuffer();
    const dm = dims(q.bbox, q.size);
    const headers = { ...cors, "content-type": "image/png", "cache-control": cacheable ? "public, max-age=2592000" : "public, max-age=3600", "x-cache": "MISS", "x-processing-units": String(pu), "x-pixel-metres": String(pixelMetres(q.bbox, dm.width, dm.height)) };
    const res = new Response(body, { status: 200, headers });
    if (cache && cacheable) ctx.waitUntil(cache.put(key, new Response(body, { headers: { "content-type": "image/png", "cache-control": "public, max-age=2592000" } })));
    return res;
  },
};
