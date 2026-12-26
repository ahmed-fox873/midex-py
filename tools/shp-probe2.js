(async () => {
  async function unzipEntries(buf) {
    const dv = new DataView(buf);
    let eocd = -1;
    for (let i = buf.byteLength - 22; i >= 0 && i > buf.byteLength - 70000; i--) if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    const count = dv.getUint16(eocd + 10, true);
    let off = dv.getUint32(eocd + 16, true);
    const out = {};
    for (let k = 0; k < count; k++) {
      if (dv.getUint32(off, true) !== 0x02014b50) break;
      const method = dv.getUint16(off + 10, true);
      const csize = dv.getUint32(off + 20, true);
      const nlen = dv.getUint16(off + 28, true), elen = dv.getUint16(off + 30, true), clen = dv.getUint16(off + 32, true);
      const lho = dv.getUint32(off + 42, true);
      const name = new TextDecoder().decode(new Uint8Array(buf, off + 46, nlen));
      off += 46 + nlen + elen + clen;
      const lnlen = dv.getUint16(lho + 26, true), lelen = dv.getUint16(lho + 28, true);
      const start = lho + 30 + lnlen + lelen;
      const data = new Uint8Array(buf, start, csize);
      let bytes;
      if (method === 0) bytes = data;
      else { const ds = new DecompressionStream("deflate-raw"); bytes = new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(ds)).arrayBuffer()); }
      out[name] = bytes;
    }
    return out;
  }
  function parseShpPolys(bytes) {
    const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const polys = []; let off = 100;
    while (off + 8 <= bytes.byteLength) {
      const len = dv.getInt32(off + 4, false) * 2; const rec = off + 8;
      const st = dv.getInt32(rec, true);
      if (st === 5 || st === 15) {
        let p = rec + 4 + 32;
        const numParts = dv.getInt32(p, true); p += 4;
        const numPoints = dv.getInt32(p, true); p += 4;
        const parts = []; for (let i = 0; i < numParts; i++) { parts.push(dv.getInt32(p, true)); p += 4; }
        const pts = []; for (let i = 0; i < numPoints; i++) { pts.push([dv.getDouble(p, true), dv.getDouble(p + 8, true)]); p += 16; }
        parts.forEach((s0, i) => { const e0 = i + 1 < parts.length ? parts[i + 1] : numPoints; polys.push(pts.slice(s0, e0)); });
      }
      if (len <= 0) break;
      off = rec + len;
    }
    return polys;
  }
  const res = await fetch("/_test/maadi2.zip");
  const buf = await res.arrayBuffer();
  const entries = await unzipEntries(buf);
  const keys = Object.keys(entries);
  const shpKey = keys.find(k => /\.shp$/.test(k));
  const dbfKey = keys.find(k => /\.dbf$/.test(k));
  const out = { keys, shpType: Object.prototype.toString.call(entries[shpKey]), shpLen: entries[shpKey].byteLength };
  try { const polys = parseShpPolys(entries[shpKey]); out.polys = polys.length; out.ring = polys[0] ? polys[0].slice(0,3) : null; out.pts = polys[0] ? polys[0].length : 0; }
  catch (e) { out.err = String(e.message); out.stack = String(e.stack).split("\n").slice(0,3).join(" | "); }
  return JSON.stringify(out);
})()
