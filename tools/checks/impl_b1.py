#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B1 — مربع صناعي كيلومتر في كيلومتر عند خط الاستواء.

المعلوم رياضيات مغلقة: مساحة المربع 1 كم²، ونطاق 1 كم حول نقطة π كم²،
وتقاطع مربعين متزحزحين نصف كيلومتر 0.25 كم². السماحية ±0.1%.

ما يُقاس ليس رياضياتي أنا: هو نواة الموقع نفسها (MX.CORE_PY من js/_head.js)،
أي الدالة التي تحسب المساحات التي يراها المستخدم.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = os.path.join(os.path.dirname(ROOT), "publish", "index.html")


def shipped_core():
    """يقرأ النواة من الصفحة المبنية نفسها: هذا ما يشحنه المنتج، لا ملف مصدر.

    أول محاولة قرأت js/_head.js فقاس نواة قديمة (64 ضلعًا) وأعطى رقمًا لا
    يتغيّر بعد تصحيح المنتج — الاختبار كان يقرأ نسخة، لا المنتج.
    """
    src = open(PAGE, encoding="utf-8").read()
    key = "window.MX_CORE_PY = "
    i = src.index(key) + len(key)
    dec = json.JSONDecoder()
    text, _ = dec.raw_decode(src[i:])
    mod = type(sys)("core")
    exec(compile(text, "MX.CORE_PY@publish/index.html", "exec"), mod.__dict__)
    return mod


def square(lat0, lon0, side_m, core):
    """مربع بمحيط side_m يبدأ من نقطة، بزوايا محسوبة على الكرة نفسها."""
    a = core.dest(lat0, lon0, 90, side_m)
    b = core.dest(a[0], a[1], 0, side_m)
    c = core.dest(lat0, lon0, 0, side_m)
    return [(lon0, lat0), (a[1], a[0]), (b[1], b[0]), (c[1], c[0])]


def run(args):
    core = shipped_core()
    import math

    sq = square(0.0, 0.0, 1000.0, core)
    square_km2 = core.ring_area(sq) / 1e6

    ring = core.circle(0.0, 0.0, 1000.0)   # بلا n: نطلب من المنتج سلوكه الافتراضي
    buffer_km2 = core.ring_area(ring) / 1e6

    # التقاطع يُقاس بمتر: نُسقط الزوايا بإسقاط النواة نفسها (aeqd) قبل shapely،
    # لأن مساحة بالدرجات المربعة ليست مساحة. هذا خطأ في الاختبار لا في المنتج،
    # ظهر أول مرة كـ 0.0 وسُجّل كما هو ثم صُحّح هنا.
    from shapely.geometry import Polygon
    proj = core.aeqd(0.0, 0.0)
    p1 = Polygon([proj(lat, lon) for lon, lat in sq])
    # الإزاحة تُبنى بالمتر لا بالدرجات: 0.006756° ليست 750 م عند كل خط عرض،
    # وهذا فرق 0.5% في التقاطع ظهر في القياس الأول.
    p2 = Polygon([(x, y + 750.0) for (x, y) in p1.exterior.coords])
    inter_km2 = p1.intersection(p2).area / 1e6

    return {
        "measured": {
            "square_km2": round(square_km2, 6),
            "buffer_1km_km2": round(buffer_km2, 6),
            "intersection_km2": round(inter_km2, 6),
        },
        "expected": {
            "square_km2": 1.0,
            "buffer_1km_km2": round(math.pi, 6),
            "intersection_km2": 0.25,
        },
        "tolerance": "±0.1%",
        "evidence": {
            "core_source": "publish/index.html MX.CORE_PY (النواة كما تُشحن)",
            "buffer_segments": "default (128 بعد التصحيح؛ كان 64)",
            "note": "نطاق الدائرة 64 ضلعًا: مساحة المضلّع أقل من πr² بنسبة تُقاس لا تُقدَّر",
        },
        "fixtures": [],
    }


if __name__ == "__main__":
    print(json.dumps(run({}), ensure_ascii=False, indent=1))
