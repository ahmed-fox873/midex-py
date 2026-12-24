# midex-cdse

A Cloudflare Worker that holds the Copernicus Sentinel Hub client secret so the
static page at ahmed-fox873.github.io/midex-py never has to.

The page calls this Worker. The Worker gets a token from Copernicus, asks for one
NDVI layer or one set of NDVI statistics, and returns only the result. The secret
never reaches the browser, the repository or the page.

## Files

| File | What it is |
| --- | --- |
| `midex-cdse-worker.js` | the Worker |
| `wrangler.jsonc` | deploy config, name and public variables. No secret in here |
| `places.json` | the fixed list of places: 27 Egyptian governorates, bbox and Arabic name |
| `wtest.mjs` | 35 checks that run under Node with a stubbed Cloudflare runtime |

## Deploy, without pasting code into a phone

1. In the Cloudflare dashboard: **Workers & Pages → Create → Workers → Connect to Git**,
   pick `ahmed-fox873/midex-py`.
2. Set the root directory to `workers/` and the deploy command to `npx wrangler deploy`.
3. **Settings → Variables and Secrets**, add:
   - `CDSE_CLIENT_ID` as a plain variable (already in `wrangler.jsonc`)
   - `CDSE_SECRET` as an encrypted **Secret**, typed straight into Cloudflare
   - `ALLOWED_ORIGINS` = `https://ahmed-fox873.github.io`
   - `MAX_MONTHLY` = `8000` (request cap) and `MAX_PU` = `9000` (processing-unit cap)
4. Optional but recommended: create a KV namespace, bind it as `BUDGET`, and put its
   id in `wrangler.jsonc`. That is what stops the month at 8,000 Copernicus requests
   instead of dying at 10,001 with an opaque error.
5. Deploy, then open `https://midex-cdse.<account>.workers.dev/v1/ndvi?bbox=31.22,29.748,31.909,30.321&month=2025-06&size=512`.

Workers Builds is free on the free plan: 3,000 build minutes a month, one concurrent
build. No card, no CLI on his machine.

## Endpoints

```
GET /v1/ndvi?bbox=w,s,e,n&month=YYYY-MM&size=256|512|1024      -> image/png, RGBA
GET /v1/ndvi-stats?bbox=w,s,e,n&month=YYYY-MM&size=256|512|1024 -> application/json
```

`bbox` is lon/lat, WGS84, at most 50 square degrees (New Valley is the largest
governorate at about 44). `size` is the long edge; the short edge follows the bbox
shape, so a wide governorate is not squashed into a square.

Stats response: `mean`, `min`, `max`, `stdev`, `percentiles`, `validPixels`,
`noDataPixels`, `coverage` (= valid / (valid + noData)), `pixelMetres`.

## Three states per pixel, and why

The layer has to show three different things, not two:

1. **a value**: NDVI, coloured on a nine-step ramp
2. **cloud or cloud shadow**: transparent, not zero
3. **no acquisition, or outside the polygon**: transparent, not zero

Cloud is masked from SCL classes 1, 3, 8, 9 and 10. **SCL 2 (dark area) is kept
visible on purpose**: it is terrain shadow, not cloud, and hiding it in a delta and
desert country would hide real ground. If that turns out to be wrong for a specific
product, change it here and say so.

This is not fussiness. A no-data pixel has band values of 0, so NDVI computes as
(0-0)/(0+0) = 0, and the ramp paints 0 as **RGB(217,204,158)**, the pale sand of bare
soil. Measured, not described: that is the "clouds counted as zero" defect. Returning
`dataMask` as the fourth channel with `image/png` makes those pixels alpha 0 instead.

## Quota, and what actually protects it

The free Copernicus account gets **10,000 Sentinel Hub requests, 10,000 processing
units and 300 requests a minute per month**. Cloudflare's free plan gives 100,000
Worker requests a day, so Copernicus is the limit, not the proxy.

- One Copernicus request per unique `bbox + month + size`, cached in Cloudflare's
  Cache API for 30 days. The bbox is rounded to three decimals, about 110 m, so two
  taps on the same field share one entry.
- Only closed months are cached. The current month is never served stale.
- The access token is held in the isolate and refreshed five minutes before it
  expires. Token requests are rate limited at 300 a minute; without this, a burst of
  visitors produces 429s.
- **Processing units are measured, not guessed.** Sentinel Hub returns what a request
  cost in the `X-ProcessingUnits-Spent` response header, and this Worker reads it,
  returns it as `x-processing-units` (and as `processingUnits` in the stats JSON), and
  adds it to the monthly KV total. So the first real call answers "how much does one
  governorate-month cost" with a number instead of an estimate.
- The client cannot send an evalscript, a collection or a mosaicking order. All of
  that is fixed here, which is what stops a visitor turning this into a general
  Copernicus proxy.

**What the cache does not protect against: a new place every time.** 10,000
first-time visitors would still empty the month. That is why `places.json` is a fixed
list and not a free-drawn polygon. 27 governorates by 12 months is 324 Copernicus
requests for a whole year of layers.

## Resolution, stated rather than implied

A governorate is big. Giza at `size=512` is **992 m per pixel**; at `size=1024` about
500 m. That is an overview, not field-level. Every image carries `x-pixel-metres` and
every stats response carries `pixelMetres` so the page can print what a pixel really
covers instead of implying 10 m everywhere. Field-level work needs a smaller bbox.

Statistics use a coarsened grid on purpose (`resx = resy` sized so the long edge is
about 1,500 pixels). A governorate at 10 m is over a billion pixels and the
Statistical API refuses it.

## Verified, and not

Verified: the request bodies, the auth header, the cache key and hit behaviour, the
five validation refusals, the CORS rule, the quota guard, the preflight, the
governorate geometry, the coarsened statistics grid and the processing-unit
passthrough. 35 checks, `node wtest.mjs`.

Not verified yet: a real Copernicus response and the PNG alpha as rendered by the
platform. The processing-unit cost is now readable from the first response instead of
assumed. The documentation says
the fourth band becomes transparency; nobody has looked at a real image yet. The first
deployed call settles all three, and if it disagrees with this file, this file is wrong.
