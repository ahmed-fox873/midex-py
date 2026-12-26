import io, sys

p = '/workspace/midex/js/figure.js'
s = io.open(p, encoding='utf-8').read()

oldA = '''    /* ---------- العنوان ---------- */
    let y = m + F(30);
    const title = opts.title || "";
    ctx.fillStyle = "#111315";
    ctx.font = font(22, 700);
    ctx.direction = ar ? "rtl" : "ltr";
    ctx.textAlign = ar ? "right" : "left";
    const tx = ar ? W - m : m;
    const wrapped = wrap(ctx, title, W - 2 * m, 2);
    for (const line of wrapped) { ctx.fillText(line, tx, y); y += F(28); }
    ctx.font = font(11.5, 500);
    ctx.fillStyle = "#5A564E";
    const sub = opts.subtitle || "";
    for (const line of wrap(ctx, sub, W - 2 * m, 2)) { ctx.fillText(line, tx, y); y += F(16); }
    y += F(10);'''

newA = '''    /* ---------- شريط العنوان ---------- */
    const titleH = F(62);
    ctx.fillStyle = "#F4F2ED";
    ctx.fillRect(m, m, W - 2 * m, titleH);
    ctx.strokeStyle = "#111315";
    ctx.lineWidth = Math.max(1, F(1.4));
    ctx.strokeRect(m, m, W - 2 * m, titleH);
    let y = m + F(30);
    const title = opts.title || "";
    ctx.fillStyle = "#111315";
    ctx.font = font(23, 700);
    ctx.direction = ar ? "rtl" : "ltr";
    ctx.textAlign = ar ? "right" : "left";
    const tx = ar ? W - m - F(12) : m + F(12);
    const wrapped = wrap(ctx, title, W - 2 * m - F(24), 1);
    for (const line of wrapped) { ctx.fillText(line, tx, y); y += F(30); }
    ctx.font = font(12, 500);
    ctx.fillStyle = "#5A564E";
    const sub = opts.subtitle || "";
    for (const line of wrap(ctx, sub, W - 2 * m - F(24), 1)) { ctx.fillText(line, tx, y); y += F(18); }
    y = m + titleH + F(8);'''

oldB = '''    /* ---------- إطار الخريطة ---------- */
    const footerH = F(46);
    const maxH = H - y - m - footerH;
    const frame = { x: m, y: y, w: W - 2 * m, h: maxH };'''

newB = '''    /* ---------- إطار الخريطة: نسبة الورقة، والامتداد يُحاط بهامش ---------- */
    const avail = H - m - y;
    const frameH = Math.round(avail * 0.58);
    const frame = { x: m, y: y, w: W - 2 * m, h: frameH };'''

oldC = '''    /* الإطار يتبع نسبة الامتداد حتى لا تُضاف مساحة لا تخصّ المكان،
       والفراغ تحته يُملأ بالمفتاح والأرقام حتى لا تبدو الورقة شريطًا في صفحة بيضاء. */
    /* الإطار يتبع نسبة الامتداد: خريطة مقروءة ورموز بمقاسها الصحيح.
       الفراغ تحته يُملأ بتخطيط حقيقي (مفتاح كبير + جدول أرقام + ملاحظات) لا بفراغ أبيض. */
    if (spanX0 > 0 && spanY0 > 0) {
      const wantH = Math.round(frame.w * (spanY0 / spanX0));
      frame.h = Math.max(Math.round(maxH * 0.40), Math.min(maxH, wantH));
    }'''

newC = '''    /* لا قصّ على نسبة البيانات: الإطار يأخذ نسبة الورقة، و mpp يحوط الامتداد بهامش
       حول المكان فلا يُقصّ شيء وتظل الرموز بمقاسها المطبوع. */'''

for tag, old in (('A', oldA), ('B', oldB), ('C', oldC)):
    if old not in s:
        sys.exit('anchor %s missing' % tag)

s = s.replace(oldA, newA).replace(oldB, newB).replace(oldC, newC)

start = s.index('''    /* المفتاح: الرموز نفسها — تحت الإطار إن وُجد متسع، وإلا داخله */''')
end = s.index('''    /* مقياس الرسم */''')

newD = '''    /* ---------- المنطقة السفلية: ثلاثة ألواح تملأ العرض ---------- */
    const items = legendItems(spec, result, lang);
    const pad = F(10);
    const lowerY = frame.y + frame.h + pad;
    const lowerH = Math.max(F(60), H - m - lowerY);
    const gap = F(8);
    const wA = Math.round((frame.w - gap * 2) * 0.30);
    const wB = Math.round((frame.w - gap * 2) * 0.26);
    const wC = frame.w - gap * 2 - wA - wB;
    const panels = [
      { x: frame.x, w: wA },
      { x: frame.x + wA + gap, w: wB },
      { x: frame.x + wA + wB + gap * 2, w: wC },
    ];
    for (const p of panels) {
      ctx.fillStyle = "#FFFFFF";
      ctx.strokeStyle = "#111315";
      ctx.lineWidth = Math.max(1, F(1.1));
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(p.x, lowerY, p.w, lowerH, F(3)); else ctx.rect(p.x, lowerY, p.w, lowerH);
      ctx.fill(); ctx.stroke();
    }
    drawLegend(ctx, { items, frame, F, ar, lang, y0: lowerY, rowH: F(26), width: wA, height: lowerH, x0: frame.x });
    drawFiguresBlock(ctx, { frame, F, ar, lang, result, spec, y: lowerY, x: panels[1].x, width: wB, rowH: F(26), height: lowerH });
    drawNotesPanel(ctx, { frame, F, ar, lang, result, spec, bm, opts, y: lowerY, x: panels[2].x, width: wC, height: lowerH });

'''

s = s[:start] + newD + s[end:]

oldE = '''    /* تذييل: المصادر والتاريخ */
    ctx.direction = ar ? "rtl" : "ltr";'''
newE = '''    /* تذييل: المصادر والتاريخ (لا يُرسم حين تملأ الألواح أسفل الورقة) */
    if (false) {
    ctx.direction = ar ? "rtl" : "ltr";'''
if oldE not in s:
    sys.exit('anchor E missing')
s = s.replace(oldE, newE)

oldE2 = '''    ctx.fillText(opts.stamp || "", ar ? m : W - m, H - m - F(8));'''
newE2 = '''    ctx.fillText(opts.stamp || "", ar ? m : W - m, H - m - F(8));
    }'''
if oldE2 not in s:
    sys.exit('anchor E2 missing')
s = s.replace(oldE2, newE2)

io.open(p, 'w', encoding='utf-8').write(s)
print('patched figure.js')
