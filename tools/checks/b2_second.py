#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B2 — التنفيذ الثاني المستقل: NDVI من مشهد Sentinel-2 L2A على شبكة الـWorker.

لماذا هذا المشهد بالذات: مسح النوافذ الصغيرة (tools/checks/fixtures/b2_window_probe.json)
قارن استجابة الصفحة بأربعة مشاهد مرشّحة في ثلاث نوافذ، فطابق مشهد ٢٣ يونيو ٢٠٢٥
متوسطَ الصفحة في نافذتين بفرق ٠.٠٠٠١ — فالصفحة استخدمت هذا المشهد لا الأقل سحابًا
في ترتيب Earth Search (٦ يونيو). الاختيار إذن مُثبت بقياس، لا مُنتقى ليطابق.

الشبكة: EPSG:4326 على resx=resy≈0.0001333° (statsRes في الـWorker = span/1500)،
وهي الشبكة التي تطلبها واجهة الإحصاء. القناع: SCL في {1,3,8,9,10} تُسقَط.

يشغّل: python3 tools/checks/b2_second.py [--write]
"""
import json
import os
import sys

import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import from_bounds

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures")
BBOX = (31.10, 29.95, 31.30, 30.10)
SCENE = "S2A_36RUU_20250623_0_L2A"
STAC = "https://earth-search.aws.element84.com/v1/search"


def find_scene():
    import urllib.request
    body = {"collections": ["sentinel-2-l2a"], "bbox": list(BBOX),
            "datetime": "2025-06-01T00:00:00Z/2025-06-30T23:59:59Z", "limit": 50,
            "query": {"eo:cloud_cover": {"lt": 30}}}
    req = urllib.request.Request(STAC, data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=60))
    for f in d["features"]:
        if f["id"] == SCENE:
            return f
    raise RuntimeError("المشهد %s غير موجود في نتائج Earth Search لهذا الشهر" % SCENE)


def compute(scene, deg=None, mask="nearest"):
    deg = deg or round(max(BBOX[2] - BBOX[0], BBOX[3] - BBOX[1]) / 1500, 8)
    W = int(round((BBOX[2] - BBOX[0]) / deg))
    H = int(round((BBOX[3] - BBOX[1]) / deg))
    dst_tf = from_origin(BBOX[0], BBOX[3], deg, deg)
    arrs = {}
    for band in ("red", "nir", "scl"):
        with rasterio.open(scene["assets"][band]["href"]) as ds:
            b = transform_bounds("EPSG:4326", ds.crs, *BBOX, densify_pts=21)
            win = from_bounds(*b, transform=ds.transform)
            src = ds.read(1, window=win).astype("float32")
            src_tf, src_crs = ds.window_transform(win), ds.crs
        dst = np.full((H, W), np.nan, np.float32)
        reproject(src, dst, src_transform=src_tf, src_crs=src_crs, dst_transform=dst_tf,
                  dst_crs="EPSG:4326", resampling=Resampling.nearest if mask == "nearest" else Resampling.bilinear,
                  dst_nodata=np.nan)
        arrs[band] = dst
    red, nir, scl = arrs["red"], arrs["nir"], arrs["scl"]
    ok = (~np.isin(scl, [1, 3, 8, 9, 10])) & np.isfinite(red) & np.isfinite(nir) & ((nir + red) > 0)
    den = np.where(ok, nir + red, 1)
    nd = np.where(ok, (nir - red) / den, np.nan)
    v = nd[np.isfinite(nd)]
    return {"scene": scene["id"], "grid": [H, W], "res_deg": deg, "resampling": mask,
            "valid_pixels": int(v.size), "mean": float(v.mean()),
            "p10": float(np.percentile(v, 10)), "p50": float(np.percentile(v, 50)),
            "p90": float(np.percentile(v, 90))}


def main():
    scene = find_scene()
    out = compute(scene)
    out["pipeline"] = ("Earth Search STAC COG, rasterio window read, reproject to EPSG:4326 at "
                       "statsRes, NDVI in numpy, SCL mask {1,3,8,9,10}")
    out["scene_choice_evidence"] = "tools/checks/fixtures/b2_window_probe.json"
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if "--write" in sys.argv:
        p = os.path.join(FIX, "b2_second_giza_2025-06.json")
        json.dump(out, open(p, "w"), ensure_ascii=False, indent=1)
        print("wrote", p)


if __name__ == "__main__":
    main()
