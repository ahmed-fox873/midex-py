#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B10 — الإحصاء المكاني: هل يطابق Gi* في الصفحة PySAL؟

اللوحة تسمّي B10 «موران العالمي وGi* وLISA» بقيم منشورة في PySAL وEsri على
مجموعتَي SIDS و911. الصفحة لا تحمل هاتين المجموعتين، ولا تحسب موران العالمي ولا
LISA أصلًا — تحسب Gi* على شبكة. فالمقارنة العادلة: نأخذ **شبكة الصفحة نفسها**
(خلية ٢٥٠ م على إطار المعادي، ٨×٧ خلية) وعدد المعالم في كل خلية كما حسبته
الصفحة، ثم نحسب Gi* بـesda.G_Local بنفس الأوزان (نطاق مسافة ١.٥×الخلية، ثنائية،
star=True) ونقارن z لكل خلية.

النتيجة ٢٦ ديسمبر: أقصى فرق ٠.٠٠٤٨ على ٥٦ خلية، ومتوسطه ٠.٠٠٢٢ — وهو تقريب
العرض لخانتين (الصفحة تطبع ٥.٤ حيث القيمة ٥.٣٩٧٧). السماحية ±0.005 هي حجم
الخانة المعروضة، لا تسامح مُختار.

ما لم يُفحَص لأنه غير موجود في المنتج: موران العالمي وLISA.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIX = os.path.join(HERE, "fixtures")
DUMP = os.path.join(FIX, "b10_hotspot_grid.json")

sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "midex", "py"))


def run(args):
    sys.path.insert(0, os.path.join(ROOT, "py"))
    import core
    import esda
    import libpysal

    d = json.load(open(DUMP, encoding="utf-8"))
    cell = d["cell_m"]
    w, s, e, n = d["bbox"]
    proj = core.aeqd(s, w)
    xe, yn = proj(n, e)
    cols = max(1, int(math.ceil(xe / cell)))
    rows = max(1, int(math.ceil(yn / cell)))

    counts = {}
    for lon, lat in d["points"]:
        x, y = proj(lat, lon)
        i, j = int(math.floor(x / cell)), int(math.floor(y / cell))
        counts[(i, j)] = counts.get((i, j), 0) + 1

    keys = [(i, j) for i in range(cols) for j in range(rows)]
    vals = np.array([counts.get(k, 0) for k in keys], dtype=float)
    xy = []
    for (i, j) in keys:
        lat, lon = core.inv_aeqd(s, w, (i + 0.5) * cell, (j + 0.5) * cell)
        xy.append(proj(lat, lon))
    xy = np.array(xy)

    wd = libpysal.weights.DistanceBand(xy, threshold=cell * 1.5, binary=True, silence_warnings=True)
    z = np.asarray(esda.G_Local(vals, wd, star=True, transform="B", permutations=0).Zs)

    page = {(r["col"], r["row"]): r["z"] for r in d["rows"]}
    diffs = []
    for idx, k in enumerate(keys):
        if k in page and math.isfinite(page[k]) and math.isfinite(float(z[idx])):
            diffs.append(abs(page[k] - float(z[idx])))
    diffs = np.array(diffs)
    if not diffs.size:
        raise RuntimeError("no comparable cells")

    return {
        "measured": {"gi_z_max_abs_diff": round(float(diffs.max()), 6)},
        "expected": {"gi_z_max_abs_diff": 0.0},
        "tolerance": "±0.005",
        "tolerance_kind": "abs",
        "tolerance_value": 0.005,
        "fixtures": [os.path.relpath(DUMP, ROOT)],
        "evidence": {
            "what": "Gi* z for every grid cell, page against esda.G_Local",
            "grid": {"cols": cols, "rows": rows, "cell_m": cell, "cells_compared": int(diffs.size)},
            "weights": "DistanceBand %.0f m, binary, star=True, transform=B" % (cell * 1.5),
            "mean_abs_diff": round(float(diffs.mean()), 6),
            "p95_abs_diff": round(float(np.percentile(diffs, 95)), 6),
            "why_tolerance": "الصفحة تطبع z بخانتين، فحجم الخانة ٠.٠٠٥ هو أرضية المقارنة لا تسامح مُختار.",
            "not_covered": "موران العالمي وLISA غير موجودين في المنتج، فلم يُفحصا.",
        },
    }


if __name__ == "__main__":
    print(json.dumps(run({}), ensure_ascii=False, indent=1))
