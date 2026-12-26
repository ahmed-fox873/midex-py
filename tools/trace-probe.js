(async () => {
  const out = {};
  for (const q of ["لمدارس المعادي","كل التحليلات المكانية لمدارس الجيزة"]) {
    window.__MXTRACE = [];
    const p = MX.plan(q);
    out[q] = { state: p.state, field: p.field || null, trace: window.__MXTRACE };
  }
  return JSON.stringify(out);
})()
