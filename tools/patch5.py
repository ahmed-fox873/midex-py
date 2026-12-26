import io, sys, re

p = '/workspace/midex/js/figure.js'
s = io.open(p, encoding='utf-8').read()

# 1) add a point->px helper next to F
old = '''    const F = (n) => Math.round(n * u);'''
new = '''    const F = (n) => Math.round(n * u);
    /* أحجام النص بالنقاط الحقيقية: 1pt = 1/72 بوصة، لا px عند 300dpi.
       F() تبقى لوحدات الرسم (الرموز والمسافات) لأنها مضبوطة عليها. */
    const PT = (pt) => Math.max(2, Math.round(pt / 72 * dpi));'''
if old not in s:
    sys.exit('F anchor missing')
s = s.replace(old, new, 1)

# 2) pass PT into the panel calls and fix the legend y key
s = s.replace(
    'drawLegend(ctx, { items, frame, F, ar, lang, y0: lowerY, rowH: F(26), width: wA, height: lowerH, x0: frame.x });',
    'drawLegend(ctx, { items, frame, F, PT, ar, lang, y: lowerY, rowH: PT(14), width: wA, height: lowerH, x0: frame.x });')
s = s.replace(
    'drawFiguresBlock(ctx, { frame, F, ar, lang, result, spec, y: lowerY, x: panels[1].x, width: wB, rowH: F(26), height: lowerH });',
    'drawFiguresBlock(ctx, { frame, F, PT, ar, lang, result, spec, y: lowerY, x: panels[1].x, width: wB, rowH: PT(15), height: lowerH });')
s = s.replace(
    'drawNotesPanel(ctx, { frame, F, ar, lang, result, spec, bm, opts, y: lowerY, x: panels[2].x, width: wC, height: lowerH });',
    'drawNotesPanel(ctx, { frame, F, PT, ar, lang, result, spec, bm, opts, y: lowerY, x: panels[2].x, width: wC, height: lowerH });')

# 3) rewrite the panel internals to use PT for type and spacing
start = s.index('  function panelHead(ctx, o, label) {')
end = s.index('  function drawScale(ctx, o) {')

new_panels = '''  function panelHead(ctx, o, label) {
    const { PT, ar, x, width, y } = o;
    ctx.fillStyle = "#111315";
    ctx.font = "700 " + PT(9.5) + 'px "Segoe UI", Tahoma, sans-serif';
    ctx.direction = ar ? "rtl" : "ltr";
    ctx.textAlign = ar ? "right" : "left";
    ctx.fillText(label, ar ? x + width - PT(5) : x + PT(5), y + PT(16));
    ctx.strokeStyle = "rgba(17,19,21,0.25)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(x + PT(4), y + PT(22));
    ctx.lineTo(x + width - PT(4), y + PT(22));
    ctx.stroke();
  }

  function drawFiguresBlock(ctx, o) {
    const { PT, ar, result, spec } = o;
    const rows = [];
    const n = result && result.counts ? result.counts.subject : null;
    if (typeof n === "number") rows.push([ar ? "العدد" : "Count", String(n)]);
    const a = spec && spec.place && spec.place.areaKm2;
    if (a) rows.push([ar ? "المساحة" : "Area", (Math.round(a * 100) / 100).toLocaleString(ar ? "ar-EG" : "en-GB") + " " + (ar ? "كم²" : "km²")]);
    if (typeof n === "number" && a) rows.push([ar ? "الكثافة" : "Density", (Math.round(n / a * 100) / 100).toLocaleString(ar ? "ar-EG" : "en-GB") + " " + (ar ? "لكل كم²" : "per km²")]);
    const cls = (spec && spec.subject) ? (ar ? spec.subject.arP : spec.subject.enP) : "";
    if (cls) rows.push([ar ? "الصنف" : "Class", cls]);
    panelHead(ctx, o, ar ? "الأرقام" : "Figures");
    let cy = o.y + PT(22) + PT(8);
    for (const [k, v] of rows) {
      ctx.font = "500 " + PT(8) + 'px "Segoe UI", Tahoma, sans-serif';
      ctx.fillStyle = "#5A564E";
      ctx.textAlign = ar ? "right" : "left";
      ctx.fillText(k, ar ? o.x + o.width - PT(5) : o.x + PT(5), cy + PT(9));
      ctx.font = "700 " + PT(11) + 'px "Segoe UI", Tahoma, sans-serif';
      ctx.fillStyle = "#111315";
      ctx.textAlign = ar ? "left" : "right";
      ctx.fillText(v, ar ? o.x + PT(5) : o.x + o.width - PT(5), cy + PT(9));
      cy += o.rowH;
    }
  }

  function drawLegend(ctx, o) {
    const { items, PT, ar } = o;
    panelHead(ctx, o, ar ? "المفتاح" : "Legend");
    let cy = o.y + PT(22) + PT(10);
    for (const it of items) {
      if (cy > o.y + (o.height || PT(400)) - PT(14)) break;
      const sx = ar ? o.x + o.width - PT(5) - PT(7) : o.x + PT(5) + PT(7);
      if (it.kind === "symbol") MX.sym.draw(ctx, it.cls, sx, cy + PT(4), F(52), { weight: F(3.4) });
      else if (it.kind === "poly") {
        ctx.fillStyle = it.fill || "rgba(0,0,0,0.1)";
        ctx.strokeStyle = it.stroke || "#111315";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.rect(sx - PT(6), cy - PT(3), PT(12), PT(7));
        ctx.fill(); ctx.stroke();
      } else if (it.kind === "line") {
        ctx.strokeStyle = "#111315";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(sx - PT(6), cy + PT(1)); ctx.lineTo(sx + PT(6), cy + PT(1));
        ctx.stroke();
      } else if (it.kind === "boundary") {
        ctx.save();
        ctx.setLineDash([PT(3), PT(2)]);
        ctx.strokeStyle = "#1F4E79";
        ctx.lineWidth = 2;
        ctx.strokeRect(sx - PT(6), cy - PT(3), PT(12), PT(7));
        ctx.restore();
      }
      ctx.fillStyle = "#111315";
      ctx.font = "500 " + PT(8.5) + 'px "Segoe UI", Tahoma, sans-serif';
      ctx.direction = ar ? "rtl" : "ltr";
      ctx.textAlign = ar ? "right" : "left";
      const lx = ar ? o.x + o.width - PT(5) - PT(17) : o.x + PT(5) + PT(17);
      ctx.fillText(String(it.label || "").slice(0, 30), lx, cy + PT(5));
      cy += o.rowH;
    }
  }

  function drawNotesPanel(ctx, o) {
    const { PT, ar, result, spec, bm, opts } = o;
    panelHead(ctx, o, ar ? "ماذا حُسب" : "What was computed");
    const lines = [];
    const n = result && result.counts ? result.counts.subject : null;
    const a = spec && spec.place && spec.place.areaKm2;
    const cls = (spec && spec.subject) ? (ar ? spec.subject.arP : spec.subject.enP) : "";
    const place = (spec && spec.place) ? (ar ? spec.place.name_ar : (spec.place.name_en || spec.place.name_ar)) : "";
    if (cls && place) lines.push(cls + " · " + place);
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

    ctx.font = "500 " + PT(8) + 'px "Segoe UI", Tahoma, sans-serif';
    ctx.direction = ar ? "rtl" : "ltr";
    ctx.textAlign = ar ? "right" : "left";
    const maxW = o.width - PT(10);
    const x0 = ar ? o.x + o.width - PT(5) : o.x + PT(5);
    let cy = o.y + PT(22) + PT(10);
    for (const line of lines) {
      for (const seg of wrap(ctx, String(line), maxW, 3)) {
        if (cy > o.y + (o.height || PT(400)) - PT(10)) return;
        ctx.fillStyle = "#111315";
        ctx.fillText(seg, x0, cy + PT(7));
        cy += PT(11);
      }
      cy += PT(3);
    }
  }

'''

s = s[:start] + new_panels + s[end:]

# 4) title band type in points
s = s.replace('    const titleH = F(62);', '    const titleH = PT(26);')
s = s.replace('''    ctx.font = font(23, 700);''', '''    ctx.font = "700 " + PT(16) + 'px "Segoe UI", "Noto Naskh Arabic", Tahoma, sans-serif';''')
s = s.replace('''    ctx.font = font(12, 500);
    ctx.fillStyle = "#5A564E";''', '''    ctx.font = "500 " + PT(9) + 'px "Segoe UI", "Noto Naskh Arabic", Tahoma, sans-serif';
    ctx.fillStyle = "#5A564E";''')
s = s.replace('''    let y = m + F(30);''', '''    let y = m + PT(15);''')
s = s.replace('''    for (const line of wrapped) { ctx.fillText(line, tx, y); y += F(30); }''',
              '''    for (const line of wrapped) { ctx.fillText(line, tx, y); y += PT(16); }''')
s = s.replace('''    for (const line of wrap(ctx, sub, W - 2 * m - F(24), 1)) { ctx.fillText(line, tx, y); y += F(18); }''',
              '''    for (const line of wrap(ctx, sub, W - 2 * m - F(24), 1)) { ctx.fillText(line, tx, y); y += PT(10); }''')
s = s.replace('''    y = m + titleH + F(8);''', '''    y = m + titleH + PT(4);''')

io.open(p, 'w', encoding='utf-8').write(s)
print('patched typography and panels')
