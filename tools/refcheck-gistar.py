#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gi* مقابل PySAL esda.G_Local — تنفيذ كتبه آخرون، لا دالة ثانية من صنعي.

الشبكة تعريفها من مخرجات كودي نفسها (col,row,lon,lat,count) — أي أن المدخل
مشترك عن قصد، والمقارنة على **الإحصاء** وحده: z لكل خلية.
    python3 tools/refcheck-gistar.py [--break]
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

# شبكة ٥×٥ بأعداد غير متناظرة: فيها ساخن وبارد ومتوسط
COUNTS = [
    [0, 1, 0, 0, 0],
    [0, 9, 7, 1, 0],
    [1, 8, 6, 2, 0],
    [0, 2, 3, 1, 0],
    [0, 0, 0, 0, 0],
]
CELL = 1000.0


def our_grid(break_it=False):
    js = r"""
    global.window = global;
    require(process.argv[1] + '/js/geo.js');
    require(process.argv[1] + '/js/compute.js');
    require(process.argv[1] + '/js/compute2.js');
    const MX = global.MX;
    const COUNTS = JSON.parse(process.argv[2]); const CELL = Number(process.argv[3]);
    const B = [];
    COUNTS.forEach((row, r) => row.forEach((c, q) => {
      for (let k = 0; k < c; k++) B.push({ id: 'x', lon: 31.25 + q * (CELL / 100000) + k * 1e-8, lat: 29.95 + r * (CELL / 111000) + k * 1e-8, tags: {} });
    }));
    const spec = { place: { bbox: [31.2, 29.9, 31.4, 30.1], polygon: null, bounded: false }, subject: { ar: 'ن', en: 'p', ar1: 'ن', en1: 'p' }, cell_m: CELL };
    const r = MX.HANDLERS.hotspot(spec, [], B);
    process.stdout.write(JSON.stringify({ rows: r.rows, figures: r.figures.map((f) => f.value) }));
    """
    out = subprocess.run(["node", "-e", js, ROOT, json.dumps(COUNTS), str(CELL)], capture_output=True, text=True)
    if out.returncode != 0:
        print("NODE FAILED", out.stderr[-600:]); sys.exit(1)
    return json.loads(out.stdout)


def esda_zs(rows, break_it=False):
    import numpy as np
    import libpysal
    from esda import G_Local
    from pyproj import CRS, Transformer
    # إحداثيات الشبكة من أرقام الصفوف لا من lon/lat المقرّبة إلى منزلة واحدة
    y = np.array([r["count"] for r in rows], dtype=float)
    # كسر مقصود حقيقي: تدريج الصفوف (R) بدل الأوزان الثنائية (B) — يغيّر z
    # فعليًا. إضافة ثابت للأعداد لا تغيّر z أصلًا (الانحرافات لا تتغيّر)،
    # فكان أول «كسر» لا يكسر شيئًا. فحص لم يُرَ يفشل ليس فحصًا.
    xy = np.array([[r["col"] * CELL, r["row"] * CELL] for r in rows])
    w = libpysal.weights.DistanceBand(list(map(tuple, xy)), threshold=CELL * 1.5, binary=True, silence_warnings=True)
    g = G_Local(y, w, star=True, transform=("R" if break_it else "B"), permutations=0)
    return np.asarray(g.Zs, dtype=float), w


def main():
    brk = "--break" in sys.argv
    ours = our_grid()
    rows = ours["rows"]
    zs_ref, w = esda_zs(rows, brk)
    zs_ours = [r["z"] for r in rows]
    nbrs = [len(w.neighbors[i]) + 1 for i in range(len(rows))]  # +1 للخلية نفسها (star)
    diffs = [abs(zs_ours[i] - zs_ref[i]) for i in range(len(rows))]
    worst = max(diffs)
    print(json.dumps({
        "truncated": len(rows) >= 500,
        "cells": len(rows), "neighbours_mean_incl_self": round(sum(nbrs) / len(nbrs), 2),
        "max_abs_z_diff": round(worst, 6), "mean_abs_z_diff": round(sum(diffs) / len(diffs), 6),
        "ours_z_range": [round(min(zs_ours), 3), round(max(zs_ours), 3)],
        "ref_z_range": [round(float(min(zs_ref)), 3), round(float(max(zs_ref)), 3)],
        "sample": [[r["col"], r["row"], r["count"], r["z"], round(float(zs_ref[i]), 3)] for i, r in enumerate(rows[:6])],
    }, ensure_ascii=False, indent=1))
    # الحدّ من القياس: الصفحة تقرّب z إلى منزلتين (٠.٠٠٥ كحدّ أقصى)، والباقي
    # فرق تنفيذ بين محرّكين. ٠.٠١ يمسك أي انحراف حقيقي ولا يمرّر تقريبًا.
    ok = worst < 0.01
    print("VERDICT", "PASS" if ok else "FAIL")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
