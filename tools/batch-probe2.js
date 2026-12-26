(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const out = { plans: {} };
  for (const q of ["لمدارس المعادي", "كل التحليلات المكانية لمدارس الجيزة"]) {
    try { const p = MX.plan(q); out.plans[q] = { state: p.state, fam: p.spec && p.spec.family, subj: p.spec && p.spec.subject && p.spec.subject.key, place: p.spec && p.spec.place && p.spec.place.name_ar }; }
    catch (e) { out.plans[q] = { err: String(e && e.message) }; }
  }
  return JSON.stringify(out);
})()
