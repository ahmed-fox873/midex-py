import io, sys

# ---------- ui.js ----------
p = '/workspace/midex/js/ui.js'
s = io.open(p, encoding='utf-8').read()

old_verify = '''    $("verify").innerHTML = '<span class="' + (agree ? "ok" : "bad") + '">' + esc(verdict) + "</span>" +
      "<span>١ <bdi>" + esc(mName(v.method_a, 1)) + "</bdi></span><span>٢ <bdi>" + esc(mName(v.method_b, 2)) + "</bdi></span>" +
      "<span>" + esc((res.rows || []).length + T(" صفًا", " rows")) + "</span>";'''

new_verify = '''    /* بلا أرقام مجرّدة بجانب النص: الرقم الوحيد في هذا السطر هو نتيجة المقارنة.
       عدد صفوف الاستجابة الخام ليس شهادة على الحساب فلا يُعرض هنا. */
    $("verify").innerHTML = '<span class="' + (agree ? "ok" : "bad") + '">' + esc(verdict) + "</span>" +
      '<span>' + esc(T("الطريقة الأولى: ", "First method: ")) + "<bdi>" + esc(mName(v.method_a, 1)) + "</bdi></span>" +
      '<span>' + esc(T("الثانية: ", "Second: ")) + "<bdi>" + esc(mName(v.method_b, 2)) + "</bdi></span>";'''
if old_verify not in s:
    sys.exit('verify anchor missing')
s = s.replace(old_verify, new_verify)

old_when = '''    const when = new Date(state.dataAt || Date.now()).toLocaleString(ar ? "ar-EG" : "en-GB", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });'''
new_when = '''    /* السنة صريحة: «٢٣ ديسمبر، ٠٤:٢٧ م» كان يُقرأ سنةً في مكانها. */
    const when = new Date(state.dataAt || Date.now()).toLocaleString(ar ? "ar-EG" : "en-GB", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });'''
if old_when not in s:
    sys.exit('when anchor missing')
s = s.replace(old_when, new_when)

io.open(p, 'w', encoding='utf-8').write(s)

# ---------- figure.js: title band fits two subtitle lines ----------
p = '/workspace/midex/js/figure.js'
s = io.open(p, encoding='utf-8').read()

old_band = '''    const titleH = PT(26);'''
new_band = '''    const titleH = PT(34);'''
if old_band not in s:
    sys.exit('band anchor missing')
s = s.replace(old_band, new_band)

old_sub = '''    for (const line of wrap(ctx, sub, W - 2 * m - F(24), 1)) { ctx.fillText(line, tx, y); y += PT(10); }'''
new_sub = '''    /* سطران للسطر الفرعي داخل الشريط، وإلا خرج تحت الإطار وانقطع */
    for (const line of wrap(ctx, sub, W - 2 * m - F(24), 2)) { ctx.fillText(line, tx, y); y += PT(10); }'''
if old_sub not in s:
    sys.exit('subtitle anchor missing')
s = s.replace(old_sub, new_sub)

old_y = '''    let y = m + PT(15);'''
new_y = '''    let y = m + PT(13);'''
s = s.replace(old_y, new_y)

io.open(p, 'w', encoding='utf-8').write(s)
print('patched ui.js and figure.js')
