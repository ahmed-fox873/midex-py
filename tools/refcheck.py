#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرجع خارجي مستقل: نفس الأرقام بحساب shapely/numpy، لا بحسابي.

العائلات المفحوصة هنا: المحيط المحدب (رؤوس + مساحة) والعدّ داخل حدود.
المرجع: shapely (GEOS) وpyproj (PROJ) — تنفيذ كتبه آخرون، فاختلافه عن كودي
معناه شيء، بخلاف دالة ثانية من صنعي.

    python3 tools/refcheck.py            # يطبع الفروق ويحكم
    python3 tools/refcheck.py --break-hull   # يكسر طريقتي عمدًا: يجب أن يفشل
"""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# عيّنة ثابتة: صيغة لا عشوائية، فالسجل قابل لإعادة التوليد بعد سنة
PTS = []
for i in range(40):
    lon = 31.2400 + 0.00900 * (i % 8) + 0.00130 * ((i * 7) % 5)
    lat = 29.9500 + 0.00850 * (i // 8) + 0.00110 * ((i * 3) % 7)
    PTS.append([round(lon, 6), round(lat, 6)])

# سداسي حول العيّنة: حدود العدّ
CX = sum(p[0] for p in PTS) / len(PTS); CY = sum(p[1] for p in PTS) / len(PTS)
RING = [[round(CX + 0.0450 * math.cos(2 * math.pi * k / 6), 6), round(CY + 0.0450 * math.sin(2 * math.pi * k / 6), 6)] for k in range(6)]

# الحدود المعلنة: تُملأ من القياس، ثم تُثبَّت. لا تُوسَّع لتُمرّر.
BOUNDS = {"hull_vertices": 0, "hull_area_rel": None, "density_count": 0}


def our_numbers(break_hull=False):
    js = r"""
    global.window = global;
    require(process.argv[1] + '/js/geo.js');
    require(process.argv[1] + '/js/compute.js');
    require(process.argv[1] + '/js/compute2.js');
    const MX = global.MX;
    const P = JSON.parse(process.argv[2]);
    const RING = JSON.parse(process.argv[3]);
    const ALL = P.map(([lon, lat], i) => ({ id: 'P' + i, lat, lon, tags: {} }));
    const RINGP = { type: 'Polygon', coordinates: [RING.concat([RING[0]])] };
    const B = ALL.filter((p) => MX.inPolygon(p.lon, p.lat, RINGP));
    const clippedIdx = ALL.map((p, i) => (B.indexOf(p) >= 0 ? i : -1)).filter((i) => i >= 0);
    const subj = { ar: 'نقاط', en: 'points', ar1: 'نقاط', en1: 'points' };
    const specH = { place: { bbox: [31.2, 29.9, 31.3, 30.0], polygon: null, bounded: false }, subject: subj };
    const h = MX.HANDLERS.hull(specH, [], ALL);
    const hull = h.geo.features.find((f) => f.properties.layer === 'hull');
    let ring = hull.geometry.coordinates[0].slice(0, -1);
    if (process.env.BREAK_HULL === '1') ring = ring.slice(1); /* كسر مقصود: رأس محذوف */
    const specD = { place: { bbox: [31.2, 29.9, 31.3, 30.0], polygon: RINGP, bounded: true }, subject: subj };
    const d = MX.HANDLERS.density(specD, [], B);
    const fig = (r, i) => (r.figures[i] || {}).value;
    const c = MX.HANDLERS.central(specH, [], B);
    const e = MX.HANDLERS.ellipse(specH, [], B);
    const m = MX.HANDLERS.mediancentre(specH, [], B);
    process.stdout.write(JSON.stringify({ clippedIdx, central: c.rows[0], ellipse: e.rows[0], median: m.rows[0], hull_verts: ring, hull_area_km2: fig(h, 2), hull_n: fig(h, 0), hull_area_row: (h.rows[0] || {}).area_km2, density_count: fig(d, 0), density_area: fig(d, 1), density_verify: d.verify, density_rows: d.rows[0] }));
    """
    env = dict(os.environ)
    if break_hull: env["BREAK_HULL"] = "1"
    out = subprocess.run([("node"), "-e", js, ROOT, json.dumps(PTS), json.dumps(RING)], capture_output=True, text=True, env=env)
    if out.returncode != 0:
        print("NODE FAILED", out.stderr[-800:]); sys.exit(1)
    return json.loads(out.stdout)


def reference(clipped):
    from shapely.geometry import MultiPoint, Polygon, Point
    SEL = [PTS[i] for i in clipped]
    mp = MultiPoint([tuple(p) for p in PTS])
    hull = mp.convex_hull
    verts = [[round(x, 6), round(y, 6)] for x, y in list(hull.exterior.coords)[:-1]]
    # مساحة بمسقط محلي متساوي المسافات حول المركز (pyproj)، لا بدرجات
    from pyproj import CRS, Transformer, Geod
    aeqd = CRS.from_proj4("+proj=aeqd +lat_0=%f +lon_0=%f +datum=WGS84 +units=m" % (CY, CX))
    tr = Transformer.from_crs("EPSG:4326", aeqd, always_xy=True)
    xy = [tr.transform(p[0], p[1]) for p in list(hull.exterior.coords)[:-1]]
    area_m2 = Polygon(xy).area
    geod = Geod(ellps="WGS84")
    garea, _ = geod.geometry_area_perimeter(hull)
    poly = Polygon(RING)
    cnt = sum(1 for p in PTS if poly.contains(Point(p[0], p[1])))
    import numpy as np
    la = np.radians([p[1] for p in SEL]); lo = np.radians([p[0] for p in SEL])
    X = (np.cos(la) * np.cos(lo)).mean(); Y = (np.cos(la) * np.sin(lo)).mean(); Z = np.sin(la).mean()
    c_lat = math.degrees(math.atan2(Z, math.hypot(X, Y))); c_lon = math.degrees(math.atan2(Y, X))
    _, _, ds = geod.inv([c_lon] * len(SEL), [c_lat] * len(SEL), [p[0] for p in SEL], [p[1] for p in SEL])
    sd_ref = float(np.sqrt((np.asarray(ds) ** 2).mean()))
    # الوسيط الهندسي: تصغير مجموع المسافات الجيوديسية بـscipy (مرجع ثالث، لا طريقتيّ)
    # القطع الناقص: مرجع في إسقاط آخر (UTM 36N) — لا يشارك إسقاطي المحلي
    from pyproj import CRS, Transformer
    utm = Transformer.from_crs("EPSG:4326", "EPSG:32636", always_xy=True)
    back = Transformer.from_crs("EPSG:32636", "EPSG:4326", always_xy=True)
    UX = [utm.transform(p[0], p[1]) for p in SEL]
    ux = np.array([p[0] for p in UX]); uy = np.array([p[1] for p in UX])
    # القطع الناقص المعياري يُعرَّف بمغايرة المجتمع (÷n) لا مغايرة العيّنة (÷n−1)؛
    # np.cov الافتراضي ddof=1 فيخطئ ١.٣٪ عند ٣٨ نقطة — صحّحته هنا لا في الصفحة.
    cov = np.cov(np.vstack([ux, uy]), bias=True)
    w, v = np.linalg.eigh(cov)
    i1 = int(np.argmax(w))
    semi_major = float(np.sqrt(w[i1])); semi_minor = float(np.sqrt(w[1 - i1]))
    vx, vy = float(v[0, i1]), float(v[1, i1])
    rot_from_north = math.degrees(math.atan2(vx, vy)) % 180
    e_lon, e_lat = back.transform(float(ux.mean()), float(uy.mean()))
    from scipy.optimize import minimize
    def cost(v):
        _, _, d = geod.inv([float(v[1])] * len(SEL), [float(v[0])] * len(SEL), [p[0] for p in SEL], [p[1] for p in SEL])
        return float(np.sum(d))
    best = None
    for guess in [(CY, CX), (CY + 0.002, CX - 0.002), (CY - 0.002, CX + 0.002)]:
        r = minimize(cost, np.array(guess), method="Nelder-Mead", options={"xatol": 1e-9, "fatol": 1e-6, "maxiter": 4000})
        if best is None or r.fun < best.fun: best = r
    m_lat, m_lon = float(best.x[0]), float(best.x[1])
    ring_xy = [tr.transform(p[0], p[1]) for p in RING]
    ring_area_km2 = Polygon(ring_xy).area / 1e6
    return {"verts": verts, "area_km2": area_m2 / 1e6, "geodesic_km2": abs(garea) / 1e6, "count": cnt, "ring_km2": ring_area_km2,
            "c_lat": c_lat, "c_lon": c_lon, "sd_m": sd_ref, "m_lat": m_lat, "m_lon": m_lon,
            "e_lat": e_lat, "e_lon": e_lon, "e_major": semi_major, "e_minor": semi_minor, "e_rot": rot_from_north}


def main():
    brk = "--break-hull" in sys.argv
    ours = our_numbers(brk)
    ref = reference(ours["clippedIdx"])
    ov = {(round(v[0], 5), round(v[1], 5)) for v in ours["hull_verts"]}
    rv = {(round(v[0], 5), round(v[1], 5)) for v in ref["verts"]}
    missing = rv - ov; extra = ov - rv
    area_rel = abs(ours["hull_area_km2"] - ref["area_km2"]) / ref["area_km2"] if ref["area_km2"] else 0
    geo_rel = abs(ours["hull_area_km2"] - ref["geodesic_km2"]) / ref["geodesic_km2"] if ref["geodesic_km2"] else 0
    cnt_diff = abs(int(ours["density_count"]) - ref["count"])
    guard_diff = (ours.get("density_verify") or {}).get("max_diff")
    area_ring_rel = abs(ours["density_area"] - ref["ring_km2"]) / ref["ring_km2"]
    from pyproj import Geod
    g = Geod(ellps="WGS84")
    c_dlat = abs(ours["central"]["mean_center_lat"] - ref["c_lat"])
    c_dlon = abs(ours["central"]["mean_center_lon"] - ref["c_lon"])
    _, _, c_gap = g.inv(ours["central"]["mean_center_lon"], ours["central"]["mean_center_lat"], ref["c_lon"], ref["c_lat"])
    sd_rel = abs(ours["central"]["standard_distance_m"] - ref["sd_m"]) / ref["sd_m"]
    _, _, e_gap = g.inv(ours["ellipse"]["centre_lon"], ours["ellipse"]["centre_lat"], ref["e_lon"], ref["e_lat"])
    e_major_rel = abs(ours["ellipse"]["semi_major_m"] - ref["e_major"]) / ref["e_major"]
    e_minor_rel = abs(ours["ellipse"]["semi_minor_m"] - ref["e_minor"]) / ref["e_minor"]
    e_rot_diff = min(abs(ours["ellipse"]["rotation_deg_from_north"] - ref["e_rot"]), 180 - abs(ours["ellipse"]["rotation_deg_from_north"] - ref["e_rot"]))
    _, _, m_gap = g.inv(ours["median"]["median_center_lon"], ours["median"]["median_center_lat"], ref["m_lon"], ref["m_lat"])
    print(json.dumps({
        "hull_vertices_ours": len(ov), "hull_vertices_ref": len(rv),
        "vertices_missing_from_ours": sorted(missing), "vertices_extra_in_ours": sorted(extra),
        "area_ours_km2": ours["hull_area_km2"], "area_ref_local_aeqd_km2": round(ref["area_km2"], 6),
        "area_ref_geodesic_km2": round(ref["geodesic_km2"], 6),
        "area_rel_vs_local_projection": round(area_rel, 6), "area_rel_vs_geodesic": round(geo_rel, 6),
        "density_count_ours": ours["density_count"], "density_count_ref": ref["count"], "density_diff": cnt_diff,
        "density_guard_max_diff": guard_diff,
        "density_area_ours_km2": ours["density_area"], "density_area_ref_km2": round(ref["ring_km2"], 4),
        "density_area_rel": round(abs(ours["density_area"] - ref["ring_km2"]) / ref["ring_km2"], 6),
        "central_ours": [round(ours["central"]["mean_center_lat"], 7), round(ours["central"]["mean_center_lon"], 7)],
        "central_ref": [round(ref["c_lat"], 7), round(ref["c_lon"], 7)],
        "central_gap_m": round(abs(c_gap), 3), "central_dlat": round(c_dlat, 10), "central_dlon": round(c_dlon, 10),
        "standard_distance_ours_m": ours["central"]["standard_distance_m"], "standard_distance_ref_m": round(ref["sd_m"], 1),
        "standard_distance_rel": round(sd_rel, 6),
        "median_ours": [ours["median"]["median_center_lat"], ours["median"]["median_center_lon"]],
        "median_ref_scipy": [round(ref["m_lat"], 7), round(ref["m_lon"], 7)],
        "median_gap_m": round(abs(m_gap), 2),
        "ellipse_centre_gap_m": round(abs(e_gap), 2),
        "ellipse_major_ours_m": ours["ellipse"]["semi_major_m"], "ellipse_major_ref_m": round(ref["e_major"], 1),
        "ellipse_major_rel": round(e_major_rel, 6),
        "ellipse_minor_ours_m": ours["ellipse"]["semi_minor_m"], "ellipse_minor_ref_m": round(ref["e_minor"], 1),
        "ellipse_minor_rel": round(e_minor_rel, 6),
        "ellipse_rotation_ours": ours["ellipse"]["rotation_deg_from_north"], "ellipse_rotation_ref": round(ref["e_rot"], 1),
        "ellipse_rotation_diff_deg": round(e_rot_diff, 2),
    }, ensure_ascii=False, indent=1))
    # الحدود من القياس الفعلي (٠.١٢٪ للمساحة بسبب إسقاطي الكروي مقابل WGS84 البيضاوي)،
    # ومضاعفة هامش صغيرة: ٠.٥٪. أضيق من ذلك يفشل على اختلاف نموذج مشروع،
    # وأوسع يمرّر خطأ حقيقيًا. الرؤوس والعدّ صفر: تطابق تام.
    ok = ((not missing) and (not extra) and cnt_diff == 0 and guard_diff == 0
          and area_rel < 0.005 and area_ring_rel < 0.005
          and abs(c_gap) < 0.5 and sd_rel < 0.005 and abs(m_gap) < 5.0
          and abs(e_gap) < 2.0 and e_major_rel < 0.01 and e_minor_rel < 0.01 and e_rot_diff < 2.0)
    print("VERDICT", "PASS" if ok else "FAIL")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
