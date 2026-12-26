const st = await (await fetch("https://tiles.openfreemap.org/styles/bright")).json();
const src = st.sources.openmaptiles || {};
let tpl = src.tiles && src.tiles[0];
if (!tpl && src.url) {
  const tj = await (await fetch(src.url)).json();
  tpl = (tj.tiles || [])[0];
}
const z = 14, lon = 31.2581, lat = 29.9598, n = Math.pow(2, z);
const x = Math.floor(((lon + 180) / 360) * n);
const rad = (lat * Math.PI) / 180;
const y = Math.floor(((1 - Math.log(Math.tan(rad) + 1 / Math.cos(rad)) / Math.PI) / 2) * n);
const url = tpl.replace("{z}", z).replace("{x}", x).replace("{y}", y);
const r = await fetch(url);
let buf = new Uint8Array(await r.arrayBuffer());
const gz = buf[0] === 0x1f && buf[1] === 0x8b;
if (gz) {
  const ds = new DecompressionStream("gzip");
  const s = new Blob([buf]).stream().pipeThrough(ds);
  buf = new Uint8Array(await new Response(s).arrayBuffer());
}
const txt = new TextDecoder("latin1").decode(buf);
const cnt = (k) => txt.split(k).length - 1;
const keys = {
  name_ar: cnt("name:ar"),
  name_latin: cnt("name:latin"),
  name_nonlatin: cnt("name:nonlatin"),
  name_en: cnt("name_en"),
  name: cnt("name"),
};
const i = txt.indexOf("name:ar");
const near = i < 0 ? null : txt.slice(Math.max(0, i - 120), i + 200).replace(/[^ -~\u00a0-\uffff]/g, ".");
return JSON.stringify({ tile: url, status: r.status, gz: gz, bytes: buf.length, keys: keys, near: near });
