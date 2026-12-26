(async () => {
  const out = {};
  for (const q of ["مدارس المعادي","لمدارس المعادي","بالمعادي مدارس","والمدارس في المعادي","للمدارس في المعادي","كل التحليلات المكانية لمدارس الجيزة"]) {
    const p = MX.plan(q);
    out[q] = { state: p.state, field: p.field || null, subj: p.spec && p.spec.subject && p.spec.subject.key, place: p.spec && p.spec.place && p.spec.place.name_ar, fam: p.spec && p.spec.family };
  }
  return JSON.stringify(out);
})()
