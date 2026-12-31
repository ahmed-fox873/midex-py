#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B4 — سطح صناعي بميل عشرة بالمئة: الميل ٥.٧١°، الاتجاه ٩٠°، التقوّس صفر،
وحجم معلوم بين سطحين.

المقيس: نواة الموقع المنشورة نفسها (`MX_CORE_PY` داخل publish/index.html)،
أي `terrain()` و`volume_between()` التي يستعملها المنتج — لا نسخة من حسابي.

السطح الصناعي: z = -0.1·x على شبكة ١٠ م، أي صعود غربًا وهبوط شرقًا، فالانحدار
٩٠° بالضبط. القيم مغلقة: الميل atan(0.1) = 5.7105931375°، والتقوّس صفر على
سطح مستوٍ، والحجم بين سطحين يفصل بينهما ١٠ م على ٣×٣ خلايا = ٩ خلايا × ١٠٠ م² × ١٠ م = ٩٠٠٠ م³.
(كتبتُ ٩٠٠ أول مرة: الخطأ كان في توقّعي لا في النواة، وسجّلته كما هو.)
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = os.path.join(os.path.dirname(ROOT), "publish", "index.html")


def shipped_core():
    src = open(PAGE, encoding="utf-8").read()
    key = "window.MX_CORE_PY = "
    i = src.index(key) + len(key)
    text, _ = json.JSONDecoder().raw_decode(src[i:])
    mod = type(sys)("core")
    exec(compile(text, "MX_CORE_PY@publish/index.html", "exec"), mod.__dict__)
    return mod


def run(args=None):
    core = shipped_core()
    cell = 10.0
    n = 5
    dem = [[-0.1 * (i * cell) for i in range(n)] for _ in range(n)]
    out = core.terrain(dem, cell, cell)
    mid = n // 2
    slope = out["slope_deg"][mid][mid]
    aspect = out["aspect_deg"][mid][mid]
    curv = out["curvature"][mid][mid]

    top = [[10.0] * 3 for _ in range(3)]
    bottom = [[0.0] * 3 for _ in range(3)]
    vol = core.volume_between(top, bottom, cell, cell)

    # سطح مستوٍ: الميل صفر، والاتجاه -1 لا صفرًا (الصفر يعني الشمال)
    flat = core.terrain([[5.0] * n for _ in range(n)], cell, cell)
    flat_slope = flat["slope_deg"][mid][mid]
    flat_aspect = flat["aspect_deg"][mid][mid]

    evidence = {
        "core_source": "publish/index.html MX_CORE_PY (الشيفرة المشحونة)",
        "surface": "z = -0.1·x، شبكة ١٠ م × ٥×٥",
        "flat_aspect_sentinel": flat_aspect,
        "flat_slope": flat_slope,
        "formula": "Horn 1981 على جوار ٣×٣، وهي صيغة ArcGIS وQGIS الافتراضية",
    }
    fixture = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "fixtures", "b4_synthetic_grade.json")
    os.makedirs(os.path.dirname(fixture), exist_ok=True)
    with open(fixture, "w", encoding="utf-8") as f:
        json.dump({"slope_deg": slope, "aspect_deg": aspect, "curvature": curv,
                   "volume_m3": vol, "evidence": evidence}, f, ensure_ascii=False, indent=1)

    return {
        "expected": {"slope_deg": round(math.degrees(math.atan(0.1)), 4),
                     "aspect_deg": 90.0, "curvature": 0.0, "volume_m3": 9000.0},
        "measured": {"slope_deg": round(slope, 4), "aspect_deg": round(aspect, 4),
                     "curvature": round(curv, 6), "volume_m3": round(vol, 1)},
        "tolerance_kind": "abs",
        "tolerance_value": 0.01,
        "fixtures": [os.path.relpath(fixture, ROOT)],
        "evidence": evidence,
    }
