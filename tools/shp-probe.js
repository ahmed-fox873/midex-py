(async () => {
  const res = await fetch("/_test/maadi2.zip");
  const buf = await res.arrayBuffer();
  const out = { bufType: Object.prototype.toString.call(buf), len: buf.byteLength };
  try {
    const dv = new DataView(buf);
    out.eocd = (() => { for (let i = buf.byteLength - 22; i >= 0; i--) if (dv.getUint32(i, true) === 0x06054b50) return i; return -1; })();
  } catch (e) { out.eocdErr = String(e.message); }
  return JSON.stringify(out);
})()
