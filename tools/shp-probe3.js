(() => {
  const b = new ArrayBuffer(16);
  const dv = new DataView(b);
  const out = { hasGetDouble: typeof dv.getDouble, protoHas: typeof DataView.prototype.getDouble,
    keys: Object.getOwnPropertyNames(Object.getPrototypeOf(dv)).slice(0, 20),
    globalDataViewIsNative: /\[native code\]/.test(String(DataView)) };
  try { dv.setFloat64(0, 1.5); out.roundTrip = dv.getFloat64(0); } catch (e) { out.err = String(e.message); }
  return JSON.stringify(out);
})()
