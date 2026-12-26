(async () => {
  const out = {};
  for (const q of ["مدارس المعادي", "لمدارس المعادي"]) {
    const p = MX.plan(q);
    out[q] = { keys: Object.keys(p), state: p.state, need: p.need, options: (p.options || []).map((o) => o.label_ar || o.fill_ar), reason_ar: p.reason_ar };
  }
  return JSON.stringify(out);
})()
