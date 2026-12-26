import io, sys

p = '/workspace/midex/js/figure.js'
s = io.open(p, encoding='utf-8').read()

start = s.index('  function drawFiguresBlock(ctx, o) {')
end = s.index('  function drawScale(ctx, o) {')

new = '''  /* الألواح الثلاثة تحت الخريطة: كل واحد يرسم داخل مستطيل جاهز، بلا صندوق خاص به */
  function panelHead(ctx, o, label) {
    const { F, ar, x, width, y } = o;
    ctx.fillStyle = "#111315";
    ctx.font = "700 " + F(10) + 'px "Segoe UI", Tahoma, sans-serif';
    ctx.direction = ar ? "rtl" : "ltr";
    ctx.textAlign = ar ? "right" : "left";
    ctx.fillText(label, ar ? x + width - F(11) : x + F(11), y + F(22));
    ctx.strokeStyle = "rgba(17,19,21,0.25)";
    ctx.lineWidth = Math.max(1, F(0.8));
    ctx.beginPath();
    ctx.moveTo(x + F(8), y + F(30));
    ctx.lineTo(x + width - F(8), y + F(30));
    ctx.stroke();
  }

  function drawFiguresBlock(ctx, o) {
    const { F, ar, lang, result, spec } = o;
    const rows = [];
    const n = result && result.counts ? result.counts.subject : null;
    if (typeof n === "number") rows.push([ar ? "العدد" : "Count", String(n)]);
    const a = spec && spec.place && spec.place.areaKm2;
    if (a) rows.push([ar ? "المساحة" : "Area", (Math.round(a * 100) / 100).toLocaleString(ar ? "ar-EG" : "en-GB") + " " + (ar ? "كم²" : "km²")]);
    if (typeof n === "number" && a) rows.push([ar ? "الكثافة" : "Density", (Math.round(n / a * 100) / 100).toLocaleString(ar ? "ar-EG" : "en-GB") + " " + (ar ? "لكل كم²" : "per km²")]);
    const cls = (spec && spec.subject) ? (ar ? spec.subject.arP : spec.subject.enP) : "";
    if (cls) rows.push([ar ? "الصنف" : "Class", cls]);
    panelHead(ctx, o, ar ? "الأرقام" : "Figures");
    let cy = o.y + F(30) + F(12);
    ctx.textBaseline = "alphabetic";
    for (const [k, v] of rows) {
      ctx.font = "500 " + F(9.5) + 'px "Segoe UI", Tahoma, sans-serif';
      ctx.fillStyle = "#5A564E";
      ctx.textAlign = ar ? "right" : "left";
      ctx.fillText(k, ar ? o.x + o.width - F(11) : o.x + F(11), cy + F(4));
      ctx.font = "700 " + F(12) + 'px "Segoe UI", Tahoma, sans-serif';
      ctx.fillStyle = "#111315";
      ctx.textAlign = ar ? "left" : "right";
      ctx.fillText(v, ar ? o.x + F(11) : o.x + o.width - F(11), cy + F(4));
      cy += F(24);
    }
  }

  function drawLegend(ctx, o) {
    const { items, F, ar } = o;
    panelHead(ctx, o, ar ? "المفتاح" : "Legend");
    let cy = o.y + F(30) + F(14);
    for (const it of items) {
      if (cy > o.y + (o.height || F(400)) - F(16)) break;
      const sx = ar ? o.x + o.width - F(11) - F(14) : o.x + F(11) + F(14);
      if (it.kind === "symbol") MX.sym.draw(ctx, it.cls, sx, cy + F(2), F(26), { weight: F(2.6) });
      else if (it.kind === "poly") {
        ctx.fillStyle = it.fill || "rgba(0,0,0,0.1)";
        ctx.strokeStyle = it.stroke || "#111315";
        ctx.lineWidth = Math.max(1, F(1.2));
        ctx.beginPath();
        ctx.rect(sx - F(12), cy - F(8), F(24), F(16));
        ctx.fill(); ctx.stroke();
      } else if (it.kind === "line") {
        ctx.strokeStyle = "#111315";
        ctx.lineWidth = Math.max(1, F(1.2));
        ctx.beginPath();
        ctx.moveTo(sx - F(12), cy); ctx.lineTo(sx + F(12), cy);
        ctx.stroke();
      } else if (it.kind === "boundary") {
        ctx.save();
        ctx.setLineDash([F(6), F(4)]);
        ctx.strokeStyle = "#1F4E79";
        ctx.lineWidth = Math.max(1, F(1.4));
        ctx.strokeRect(sx - F(12), cy - F(8), F(24), F(16));
        ctx.restore();
      }
      ctx.fillStyle = "#111315";
      ctx.font = "500 " + F(10) + 'px "Segoe UI", Tahoma, sans-serif';
      ctx.direction = ar ? "rtl" : "ltr";
      ctx.textAlign = ar ? "right" : "left";
      const lx = ar ? o.x + o.width - F(11) - F(34) : o.x + F(11) + F(34);
      ctx.fillText(String(it.label || "").slice(0, 28), lx, cy + F(3));
      cy += F(26);
    }
  }

  function drawNotesPanel(ctx, o) {
    const { F, ar, result, spec, bm, opts } = o;
    panelHead(ctx, o, ar ? "ماذا حُسب" : "What was computed");
    const lines = [];
    const n = result && result.counts ? result.counts.subject : null;
    const a = spec && spec.place && spec.place.areaKm2;
    const cls = (spec && spec.subject) ? (ar ? spec.subject.arP : spec.subject.enP) : "";
    const place = (spec && spec.place) ? (ar ? spec.place.name_ar : (spec.place.name_en || spec.place.name_ar)) : "";
    if (cls && place) lines.push((ar ? "" : "") + cls + " · " + place);
    if (typeof n === "number" && a) {
      lines.push(ar
        ? "العدد " + n + " داخل " + (Math.round(a * 100) / 100) + " كم²، والكثافة " + (Math.round(n / a * 100) / 100) + " لكل كم²."
        : n + " features inside " + (Math.round(a * 100) / 100) + " km², density " + (Math.round(n / a * 100) / 100) + " per km².");
    }
    const excluded = result && typeof result.excluded === "number" ? result.excluded : null;
    if (excluded) lines.push(ar ? excluded + " معلمًا خارج الحدود لم يُحتسب." : excluded + " features outside the boundary were excluded.");
    if (spec && spec.place && spec.place.boundaryKind) {
      lines.push(ar ? "الحدود: " + spec.place.boundaryKind + (spec.place.boundarySource ? " · " + spec.place.boundarySource : "")
        : "Boundary: " + spec.place.boundaryKind + (spec.place.boundarySource ? " · " + spec.place.boundarySource : ""));
    }
    lines.push((ar ? "المصدر: " : "Source: ") + ((bm.attr ? bm.attr + " · " : "") + (opts.attribution || "")));
    if (opts.footnote) lines.push(opts.footnote);
    lines.push((ar ? "تاريخ الرسم: " : "Drawn: ") + new Date().toLocaleDateString(ar ? "ar-EG" : "en-GB") + " · " + (opts.stamp || ""));

    ctx.font = "500 " + F(9.5) + 'px "Segoe UI", Tahoma, sans-serif';
    ctx.direction = ar ? "rtl" : "ltr";
    ctx.textAlign = ar ? "right" : "left";
    const maxW = o.width - F(22);
    const x0 = ar ? o.x + o.width - F(11) : o.x + F(11);
    let cy = o.y + F(30) + F(14);
    for (const line of lines) {
      for (const seg of wrap(ctx, String(line), maxW, 3)) {
        if (cy > o.y + (o.height || F(400)) - F(12)) return;
        ctx.fillStyle = "#111315";
        ctx.fillText(seg, x0, cy);
        cy += F(15);
      }
      cy += F(4);
    }
  }

'''

s = s[:start] + new + s[end:]
io.open(p, 'w', encoding='utf-8').write(s)
print('rewrote panels')
