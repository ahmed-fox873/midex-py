#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B17 — مكان لا يُحلَّل على مضلّع إداري لا يحتويه.

الحالة التي كشفت العيب: «المعادي» أُخذت لها «المعادي الجديدة» (31.269–31.368)،
شرق الإطار المطلوب بثمانية كيلومترات، فصار كل رقم منسوبًا إلى أرض أخرى.

المقيس: الصفحة الحيّة. الحكم: للمعادي، إما أن تُقال حدود تحتوي المكان (مساحة
معقولة لحيّ: ≤ 6 كم²)، وإما أن يُقال صراحةً إن الإطار مربع بلا حدود. ومضلّع
18.31 كم² باسم «المعادي الجديدة» فشل هذا الفحص قبل الإصلاح.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page  # noqa: E402

CASES = [("كثافة الصيدليات في المعادي", 6.0),
         ("٥٠٠ متر حول المدارس في المعادي", 6.0)]


def run(args=None):
    rows, ok_all = [], True
    for q, max_km2 in CASES:
        r = page.ask(q)
        text = (r.get("decision") or "") + " " + (r.get("figures") or "") + " " + (r.get("state") or "")
        framed = ("إطار" in text) or ("دائرة" in text) or ("لا حدود إدارية" in text)
        # أكبر مساحة مذكورة في النص بالكيلومتر المربع
        import re
        areas = [float(m) for m in re.findall(r"([0-9]+(?:\.[0-9]+)?)\s*كم²", text)]
        used = max(areas) if areas else None
        within = (used is None) or (used <= max_km2)
        ok = bool(framed or within)
        rows.append({"query": q, "framed_or_circle": framed, "area_km2": used, "ok": ok, "text": text.strip()[:200]})
        ok_all = ok_all and ok
    return {
        "expected": {"places_on_a_containing_unit": len(CASES)},
        "measured": {"places_on_a_containing_unit": sum(1 for r in rows if r["ok"])},
        "tolerance_kind": "min",
        "tolerance_value": len(CASES),
        "evidence": {"cases": rows, "site": page.SITE,
                     "rule": "إما حدود تحتوي المكان (≤ 6 كم² لحيّ)، وإما إطار/دائرة معلنة؛ ومضلّع في مكان آخر يفشل"},
    }
