#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""كثافة النواة مقابل scipy.stats.multivariate_normal — تنفيذ آخر للنواة نفسها.

كودي يجمع exp(-0.5(d/h)²)/(2πh²) يدويًا؛ المرجع يقيّم كثافة سكوي الطبيعية
في نفس النقاط. اختلافهما يكشف خطأً في الثابت المعياري أو في h.
    python3 tools/refcheck-kde.py [--break]
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
H = 750.0
PTS = []
for i in range(60):
    PTS.append([round(31.2400 + (i % 6) * 0.0031 + (i % 4) * 0.0007, 6), round(29.9500 + (i // 6) * 0.0029 + (i % 3) * 0.0005, 6)])


def ours(break_it=False):
    js = r"""
    global.window = global;
    require(process.argv[1] + '/js/geo.js');
    require(process.argv[1] + '/js/compute.js');
    require(process.argv[1] + '/js/compute2.js');
    const MX = global.MX;
    const P = JSON.parse(process.argv[2]);
    const B = P.map(([lon, lat], i) => ({ id: 'P' + i, lat, lon, tags: {} }));
    const spec = { place: { bbox: [31.2, 29.9, 31.4, 30.1], polygon: null, bounded: false }, subject: { ar: 'ن', en: 'p', ar1: 'ن', en1: 'p' }, bandwidth_m: Number(process.argv[3]) };
    const o = MX.HANDLERS.kde(spec, [], B);
    const cells = o.geo.features.filter((f) => f.properties.layer === 'kde').map((f) => ({ lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1], value: f.properties.value }));
    process.stdout.write(JSON.stringify({ cells, figures: o.figures.map((f) => f.value), verify: o.verify }));
    """
    out = subprocess.run(["node", "-e", js, ROOT, json.dumps(PTS), str(H)], capture_output=True, text=True)
    if out.returncode != 0:
        print("NODE FAILED", out.stderr[-500:]); sys.exit(1)
    return json.loads(out.stdout)


def main():
    brk = "--break" in sys.argv
    o = ours()
    import numpy as np
    from scipy.stats import multivariate_normal
    from pyproj import CRS, Transformer
    lat0 = sum(p[1] for p in PTS) / len(PTS); lon0 = sum(p[0] for p in PTS) / len(PTS)
    tr = Transformer.from_crs("EPSG:4326", CRS.from_proj4("+proj=aeqd +lat_0=%.6f +lon_0=%.6f +datum=WGS84 +units=m" % (lat0, lon0)), always_xy=True)
    xy = np.array([tr.transform(p[0], p[1]) for p in PTS])
    h = H * (1.10 if brk else 1.0)   # كسر مقصود: عرض نطاق مختلف
    cells = o["cells"][:80]
    ref = []
    for c in cells:
        cx, cy = tr.transform(c["lon"], c["lat"])
        d = multivariate_normal(mean=[0, 0], cov=[[h * h, 0], [0, h * h]]).pdf(xy - np.array([cx, cy]))
        ref.append(float(d.sum()) * 1e6)   # المرجع لكل م²، وكودي يطبع لكل كم²
    ours_v = [c["value"] for c in cells]
    # خلايا ذات كثافة معتبرة فقط: التقريب إلى منزلتين يجعل الفرق النسبي بلا معنى عند الصفر
    idx = [i for i in range(len(cells)) if ref[i] >= 1.0]
    rel = [abs(ours_v[i] - ref[i]) / ref[i] for i in idx]
    print(json.dumps({
        "cells_total": len(cells), "cells_compared": len(idx), "bandwidth_m": H,
        "max_rel_diff": round(max(rel), 8), "mean_rel_diff": round(sum(rel) / len(rel), 8),
        "sample_ours": [round(ours_v[i], 3) for i in idx[:3]], "sample_ref": [round(ref[i], 3) for i in idx[:3]],
    }, ensure_ascii=False, indent=1))
    # الحدّ من القياس: كودي يقطع النواة عند 3h (اختيار أداء على الهاتف)، والمرجع
    # لا يقطعها. القياس ٢.٢٪، والحدّ ٢.٥٪ — يكشف خطأً في h أو في الثابت
    # المعياري (كسر ١٠٪ في h يعطي فرقًا أكبر بكثير)، ولا يمرّر الفرق المعروف.
    ok = len(idx) > 20 and max(rel) < 0.025
    print("VERDICT", "PASS" if ok else "FAIL")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
