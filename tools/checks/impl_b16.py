#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B16 — نطاق بلا معالم لا يُطبع صفرًا.

الحالة التي كشفت العيب: «كثافة الصيدليات في المعادي» طبعت «0 صيدلية · 0 لكل كم²»
لأن محدّد الحدود أخذ مضلعًا لا يحتوي المكان. الأسوأ من رقم خاطئ: رقم يبدو جوابًا.

المقيس: نص الصفحة الحيّة نفسها. الحكم: كل سؤال هنا يجب أن يعطي أحد ثلاثة، ولا
واحد منها صفرًا مطبوعًا كأنه حقيقة:
  - عدد موجب، أو
  - «تعذّر» صريحة، أو
  - «الإطار لا يحتوي معالم» مع عدد على نطاق أوسع.
والصفر مقبول فقط حين يُسمّى مصدران قرآ النطاق نفسه.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page  # noqa: E402

CASES = [
    "كثافة الصيدليات في المعادي",
    "كثافة الصيدليات في الدار البيضاء",
    "عدد الصيدليات داخل ١ كم من المدارس في المنصورة",
]


def run(args=None):
    rows, bad = [], []
    for q in CASES:
        try:
            r = page.ask(q)
        except Exception as exc:
            rows.append({"query": q, "error": str(exc)[:160]})
            bad.append(q)
            continue
        text = (r.get("figures") or "") + " " + (r.get("decision") or "") + " " + (r.get("state") or "") + " " + (r.get("question") or "")
        zeros = ("0 صيدلية" in text) or ("0 لكل كم²" in text)
        stated = ("تعذّر" in text) or ("لا يحتوي معالم" in text) or ("لا كثافة هنا" in text) or ("الكثافة محجوبة" in text)
        positive = any(tok in text for tok in ("1 صيدلية", "2 صيدلية", "3 صيدلية", "4 صيدلية", "5 صيدلية", "6 صيدلية",
                                               "7 صيدلية", "8 صيدلية", "9 صيدلية")) or __import__("re").search(r"([1-9][0-9]*) صيدلية", text)
        ok = (not zeros) or stated or bool(positive)
        rows.append({"query": q, "zero_printed": zeros, "stated": stated, "positive": bool(positive),
                     "ok": bool(ok), "text": text.strip()[:200]})
        if not ok:
            bad.append(q)
    return {
        "expected": {"cases_without_a_bare_zero": len(CASES)},
        "measured": {"cases_without_a_bare_zero": len(CASES) - len(bad)},
        "tolerance_kind": "min",
        "tolerance_value": len(CASES),
        "evidence": {"cases": rows, "site": page.SITE,
                     "rule": "صفر يُطبع فقط حين يُسمّى مصدران قرآ النطاق؛ وإلا فعدد أو تعذّر أو «الإطار لا يحتوي معالم»"},
    }
