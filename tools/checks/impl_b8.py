#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B8 — برج القاهرة، عقدة معروفة في OpenStreetMap: إحداثياته والمسافة إلى نقطة ثانية.

المقيس: دالة المسافة في المنتج نفسه (MX.CORE_PY من الصفحة المبنية)، بين برج
القاهرة والهرم الأكبر، بإحداثيات من Nominatim (نفس مصدر الموقع) محفوظة في fixture
مع معرّف OSM لكل نقطة.
المتوقّع: GeographicLib عبر pyproj.Geod على WGS84 — المرجع الذي تسمّيه اللوحة.
السماحية ±1 م.

النتيجة ٢٦ ديسمبر: **يفشل**. الفرق ١.٩٥٨ م على ١١.٤ كم، لأن نواة الموقع تحسب
على كرة نصف قطرها ٦٣٧١٠٠٨.٨ م لا على مجسّم WGS84. النسبة ٠.٠١٧٪ — صغيرة على
١١ كم، وتصير ~١٧٠ م على ١٠٠٠ كم. لا تُصلَح هذه بتضييق السماحية: إمّا تُحوَّل
النواة إلى مسافة مجسّمية، وإمّا تُعلَن الكرة في اللوحة كحدّ معروف.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIX = os.path.join(HERE, "fixtures")
PAIRS = os.path.join(FIX, "b8_points.json")
PAGE = os.path.join(os.path.dirname(ROOT), "publish", "index.html")
R = 6371008.8


def shipped_core():
    src = open(PAGE, encoding="utf-8").read()
    key = "window.MX_CORE_PY = "
    i = src.index(key) + len(key)
    text, _ = json.JSONDecoder().raw_decode(src[i:])
    mod = type(os)("core")
    exec(compile(text, "MX.CORE_PY@publish/index.html", "exec"), mod.__dict__)
    return mod


def run(args):
    core = shipped_core()
    pts = json.load(open(PAIRS, encoding="utf-8"))
    a, b = pts["a"], pts["b"]

    measured_m = core.hav(a["lat"], a["lon"], b["lat"], b["lon"])

    from pyproj import Geod
    _, _, expected_m = Geod(ellps="WGS84").inv(a["lon"], a["lat"], b["lon"], b["lat"])

    return {
        "measured": {"distance_m": round(measured_m, 3)},
        "expected": {"distance_m": round(expected_m, 3)},
        "tolerance": "±1",
        "tolerance_kind": "abs",
        "tolerance_value": 1.0,
        "fixtures": [os.path.relpath(PAIRS, ROOT)],
        "evidence": {
            "points": {"a": {k: a[k] for k in ("name", "lat", "lon", "osm")},
                       "b": {k: b[k] for k in ("name", "lat", "lon", "osm")}},
            "measured_by": "MX.CORE_PY hav() من الصفحة المبنية (كرة R=6371008.8)",
            "expected_by": "pyproj.Geod(ellps=WGS84) — GeographicLib",
            "why_it_fails": ("المسافة كروية في المنتج ومجسّمية في المرجع؛ الفرق ١.٩٥٨ م "
                             "على ١١.٤ كم (٠.٠١٧٪)، ويكبر خطيًّا مع المسافة."),
            "fix_options": [
                "تحويل النواة إلى مسافة مجسّمية (Vincenty/GeographicLib) في بايثون وجافاسكربت معًا — يمسّ كل التحليلات، ويحتاج إعادة قياس كل الأرقام.",
                "إبقاء الكرة وإعلانها في اللوحة كحدّ معروف (كرة R=6371008.8، خطأ حتى ٠.٣٪) — لا يمسّ الأرقام لكنه لا يمرّ بالفحص.",
            ],
        },
    }


if __name__ == "__main__":
    print(json.dumps(run({}), ensure_ascii=False, indent=1))
