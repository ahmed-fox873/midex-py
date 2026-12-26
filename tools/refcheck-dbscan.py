#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DBSCAN مقابل sklearn.cluster.DBSCAN — تنفيذ آخر للقاعدة نفسها.

الإسقاط في المرجع من pyproj (ليس إسقاطي)، والقاعدة هي الإحصاء المقارَن.
    python3 tools/refcheck-dbscan.py [--break]
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
EPS, MINPTS = 200.0, 4

PTS = []
for i in range(40):   # عنقودان
    PTS.append([round(31.2400 + (i % 2) * 0.010 + (i % 7) * 0.00013, 6), round(29.9500 + (i % 2) * 0.010 + (i % 5) * 0.00011, 6)])
for i in range(12):   # ضوضاء متفرقة
    PTS.append([round(31.2450 + (i % 3) * 0.0017, 6), round(29.9440 + (i // 3) * 0.0016, 6)])


def ours(break_it=False):
    js = r"""
    global.window = global;
    require(process.argv[1] + '/js/geo.js');
    require(process.argv[1] + '/js/compute.js');
    require(process.argv[1] + '/js/compute2.js');
    const MX = global.MX;
    const P = JSON.parse(process.argv[2]);
    const B = P.map(([lon, lat], i) => ({ id: 'P' + i, lat, lon, tags: {} }));
    const spec = { place: { bbox: [31.2, 29.9, 31.4, 30.1], polygon: null, bounded: false }, subject: { ar: 'ن', en: 'p', ar1: 'ن', en1: 'p' }, eps_m: Number(process.argv[3]), minpts: Number(process.argv[4]) };
    const o = MX.HANDLERS.cluster(spec, [], B);
    const labs = o.geo.features.filter((f) => f.properties.layer !== 'subject').map((f) => f.properties.layer === 'noise' ? -1 : f.properties.cluster);
    process.stdout.write(JSON.stringify({ labels: labs, rows: o.rows, verify: o.verify }));
    """
    env = dict(os.environ)
    out = subprocess.run(["node", "-e", js, ROOT, json.dumps(PTS), str(EPS), str(MINPTS)], capture_output=True, text=True, env=env)
    if out.returncode != 0:
        print("NODE FAILED", out.stderr[-500:]); sys.exit(1)
    return json.loads(out.stdout)


def ref(break_it=False):
    import numpy as np
    from sklearn.cluster import DBSCAN
    from pyproj import CRS, Transformer
    lat0 = sum(p[1] for p in PTS) / len(PTS); lon0 = sum(p[0] for p in PTS) / len(PTS)
    tr = Transformer.from_crs("EPSG:4326", CRS.from_proj4("+proj=aeqd +lat_0=%.6f +lon_0=%.6f +datum=WGS84 +units=m" % (lat0, lon0)), always_xy=True)
    xy = np.array([tr.transform(p[0], p[1]) for p in PTS])
    eps = EPS * (0.5 if break_it else 1.0)   # كسر مقصود: نطاق مختلف
    m = DBSCAN(eps=eps, min_samples=MINPTS).fit(xy)
    return m.labels_


def main():
    brk = "--break" in sys.argv
    o = ours()
    r = ref(brk)
    from sklearn.metrics import adjusted_rand_score
    import numpy as np
    a = np.array(o["labels"]); b = np.array(r)
    ari = adjusted_rand_score(a, b)
    n_ours = len({x for x in a if x >= 0}); n_ref = len({x for x in b if x >= 0})
    noise_ours = int((a < 0).sum()); noise_ref = int((b < 0).sum())
    print(json.dumps({
        "points": len(a), "eps_m": EPS, "minPts": MINPTS,
        "clusters_ours": n_ours, "clusters_ref": n_ref,
        "noise_ours": noise_ours, "noise_ref": noise_ref,
        "adjusted_rand_index": round(float(ari), 6),
        "ours_sizes": sorted([int((a == k).sum()) for k in set(a) if k >= 0], reverse=True),
        "ref_sizes": sorted([int((b == k).sum()) for k in set(b) if k >= 0], reverse=True),
    }, ensure_ascii=False, indent=1))
    ok = n_ours == n_ref and noise_ours == noise_ref and ari > 0.999
    print("VERDICT", "PASS" if ok else "FAIL")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
