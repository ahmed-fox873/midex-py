(async () => {
  const out = {};
  for (const q of ["لمدارس المعادي", "مدارس المعادي", "كل التحليلات المكانية لمدارس المعادي"]) {
    try { const p = MX.plan(q); out[q] = { state: p.state, fam: p.spec && p.spec.family, subj: p.spec && p.spec.subject && p.spec.subject.key, place: p.spec && p.spec.place && p.spec.place.name_ar, need: p.need || p.ask || null }; }
    catch (e) { out[q] = { err: String(e && e.message) }; }
  }
  out.stamp = window.MX_BUILD_STAMP || null;
  out.schoolAr = (MX.FEATURES && MX.FEATURES.school) ? MX.FEATURES.school.ar.slice(0, 4) : null;
  return JSON.stringify(out);
})()
