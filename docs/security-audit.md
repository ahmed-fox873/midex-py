# Midex Py — security audit

Written 27 December 2026 against the live build **vdeadf928**
(https://ahmed-fox873.github.io/midex-py/). It states what the product does, what it
does not do, and where the limits are. Nothing here is inferred from intent; each
line was checked against the served bytes or the source in `/workspace/midex`.

## 1. Shape of the thing

- One static HTML page, 822 KB, served by GitHub Pages over HTTPS. No application
  server of ours, no database, no accounts, no cookies of ours.
- All computation runs in the visitor's browser. There is no server-side state that
  a visitor could change for anyone else.
- The page loads **no third-party JavaScript and no third-party CSS**. Every script
  and style is inline in the single file; the only external `<link>` is a data-URI
  favicon. This is the strongest structural property the site has: there is no
  supply-chain path through a CDN script tag.
- One component of ours runs off the page: a Cloudflare Worker
  (`midex-cdse.ahissen617.workers.dev`) that proxies Copernicus Sentinel Hub.

## 2. Secrets

- **No secret in the served bundle.** Scanned the served `index.html` for
  `sk-…`, `AIza…`, `ghp_…`, and `Bearer <token>` patterns: no match.
- The Copernicus client secret lives only in the Worker as a Cloudflare secret
  (`CDSE_SECRET`); the browser receives PNG bytes or JSON and never the credential.
  The Worker also refuses to take a formula from the client: the index formula is
  looked up from a table inside the Worker, so a caller cannot turn the proxy into an
  arbitrary-request path into Sentinel Hub.
- The AI key is the visitor's own. It is entered in the page, stored in
  `localStorage` under `mx-ai-key`, and sent **from the browser** to Google
  (`generativelanguage.googleapis.com`) or OpenAI (`api.openai.com`). It never
  passes through our infrastructure. Consequences, stated plainly: any script
  running in that page could read it, and the visitor's key is visible to the
  provider. The page should be used with a key the visitor is willing to have in
  that browser.

## 3. Every third-party request, and what it carries

| Host | When | What it receives |
| --- | --- | --- |
| `tile.openstreetmap.org` | map drawn | viewport tile numbers, IP, user agent |
| `server.arcgisonline.com` | satellite basemap chosen | same |
| `nominatim.openstreetmap.org` | a place is named | the place text the visitor typed |
| `overpass-api.de`, `overpass.kumi.systems`, `overpass.private.coffee`, `overpass.openstreetmap.ru`, `overpass.osm.jp`, `overpass.osm.ch`, `maps.mail.ru` | features fetched | bounding box and tag filter of the query |
| `www.geoboundaries.org` | administrative boundary needed | admin unit name and level |
| `midex-cdse.ahissen617.workers.dev` | an index is drawn | index id, bbox, month, image size |
| `sh.dataspace.copernicus.eu` | reached only via the Worker | the Worker's Copernicus token, never the visitor's |
| `generativelanguage.googleapis.com`, `api.openai.com` | only if the visitor supplied a key | the request text and the planner prompt |

What is not sent anywhere: uploaded files (parsed in the page), the analysis results,
and anything from `localStorage` other than the AI key to the AI provider.

## 4. What a visitor can tamper with

Everything client-side, and only for themselves:

- `localStorage`: the AI key, the pinned Overpass mirror (`mx-mirror`), the
  last-good-read timestamp (`mx-lastgood`), and cached reads. A tampered cache can
  mislead that visitor's own screen and nothing else.
- The uploaded file: parsed locally; it never leaves the browser.
- The DOM: a visitor can edit what their own screen shows. Since results are
  computed in their browser, this affects no one else and cannot forge a claim for
  another person.

There is no shared state, so there is no stored-XSS path between visitors.

## 5. What a static host can and cannot give

- **Can**: HTTPS with HSTS (GitHub Pages enforces it), an immutable build stamp, and
  served bytes that can be hashed against the repository. The build pipeline checks
  exactly that: the served build stamp and the sha256 of the docs files are compared
  with the repo after every publish.
- **Cannot**: custom security headers. GitHub Pages does not let us set
  `Content-Security-Policy`, `X-Frame-Options`, `Referrer-Policy`,
  `Permissions-Policy`, or COOP/COEP. The page therefore cannot forbid being framed
  by another site, and cannot restrict which origins it may talk to. Both are
  written here rather than implied to be handled.
- **Cannot**: server-side rate limiting, request logging, or the ability to revoke a
  cached copy. Anything served stays served.

## 6. Known limits, written down

1. The Worker is a public endpoint. Anyone who learns its URL can spend the
   Copernicus quota behind it. Rate limiting and origin checking belong in the
   Worker; today the honest statement is that the URL is not secret.
2. Overpass mirrors see the queries. A malicious or broken mirror can return wrong
   data. The site compares two sources for counts and refuses on disagreement, but
   that guard covers counts, not every layer.
3. A missing answer is never presented as an empty place: the page distinguishes
   "no data returned" from "nothing there" in the source comments and in the state
   panel. Where that distinction fails, it is a defect, not a security property.
4. No authentication, no accounts, no private data stored on any server we run.

## 7. What I did not finish

- A full sweep of the 18 `innerHTML` writes in `js/ui.js` that do not call `esc()`.
  The ones I opened build static markup and fill text with `textContent`; the rest
  need the same check before this audit can claim there is no HTML-injection path
  from a third-party string (a place name from Nominatim is the realistic candidate).
- A CSP that would work under GitHub Pages: `Content-Security-Policy` via a meta tag
  is possible and would at least restrict `connect-src` and `script-src` to the
  origins in the table above. Not implemented yet.
