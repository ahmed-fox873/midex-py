#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B3 — المنصورة (الدقهلية)، يوليو ٢٠٢٥: نسبة الغطاء النباتي من مساحة المحافظة.

المقيس: **منتج الموقع نفسه** — صورة NDVI التي يخدمها الـWorker الحيّ
(/v1/ndvi) على إطار الدقهلية لشهر ٢٠٢٥-٠٧. الصورة مصبوغة بسلّم VEG، والسلّم
منفصل (تسع درجات)، فكل لون فيها يقابل درجة. القياس: نسبة البكسلات التي درجتها
≥ ٠.٣. لا يُعتمد على ذاكرة ولا على لقطة محفوظة: الشبكة تُقرأ عند التشغيل، وإن
تعذّر الوصول فالفحص خطأ لا نجاح.

المتوقّع: ESA WorldCover 2021 (10 م، COG عام على S3) على الإطار نفسه: نسبة
الفئات النباتية (شجر، شجيرات، عشب، محاصيل، أراضٍ رطبة، مانغروف) من البكسلات
الصالحة.

حدّان يُقالان لا يُخفَيان:
- WorldCover إصدار ٢٠٢١ والقياس ٢٠٢٥، فالتغيّر الحقيقي في الغطاء يدخل الفرق.
- العتبة ٠.٣ عرفٌ في الأدبيات، وليست حدًّا فاصلًا في WorldCover.

السماحية: ±٣ نقاط.
"""
import io
import json
import os
import urllib.request

import numpy as np
import rasterio
from rasterio.windows import from_bounds
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIX = os.path.join(HERE, "fixtures")

WORKER = "https://midex-cdse.ahissen617.workers.dev"
BBOX = (30.90, 30.50, 31.95, 31.65)   # الدقهلية
MONTH = "2025-07"
WORLDCOVER = ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
              "ESA_WorldCover_10m_2021_v200_N30E030_Map.tif")
VEG_CLASSES = (10, 20, 30, 40, 90, 95)   # شجر، شجيرات، عشب، محاصيل، أراضٍ رطبة، مانغروف
NDVI_THRESHOLD = 0.3
# سلّم VEG كما في الـWorker المنشور؛ كل لون في الصورة يقابل درجة منه.
RAMP = [[0, [0.75, 0.75, 0.75]], [0.1, [0.85, 0.8, 0.62]], [0.2, [0.8, 0.78, 0.51]],
        [0.3, [0.69, 0.76, 0.38]], [0.4, [0.57, 0.75, 0.32]], [0.5, [0.44, 0.64, 0.25]],
        [0.6, [0.31, 0.54, 0.18]], [0.7, [0.19, 0.43, 0.11]], [1, [0.06, 0.33, 0.04]]]


def site_share():
    """نسبة الغطاء النباتي من صورة الموقع: كل بكسل يُردّ إلى درجة السلّم."""
    q = "month=%s&bbox=%s&size=512" % (MONTH, ",".join("%.2f" % v for v in BBOX))
    req = urllib.request.Request(WORKER + "/v1/ndvi?" + q,
                                 headers={"user-agent": "midex-check/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        blob = r.read()
    im = Image.open(io.BytesIO(blob)).convert("RGBA")
    a = np.asarray(im).astype(int)
    valid = a[:, :, 3] > 0
    if not valid.any():
        raise RuntimeError("صورة بلا بكسلات صالحة")
    stops = np.array([s[0] for s in RAMP])
    cols = np.array([[round(c * 255) for c in s[1]] for s in RAMP])
    flat = a[:, :, :3][valid]
    d = ((flat[:, None, :] - cols[None, :, :]) ** 2).sum(axis=2)
    idx = d.argmin(axis=1)
    gap = int(d.min(axis=1).max())
    if gap > 3:
        raise RuntimeError("لون في الصورة لا يقابل أي درجة في السلّم (فرق %d) — السلّم تغيّر، والقياس باطل" % gap)
    vals = stops[idx]
    share = float((vals >= NDVI_THRESHOLD).mean() * 100.0)
    return round(share, 1), {"valid_px": int(valid.sum()), "ramp_gap": gap,
                             "image_px": [int(a.shape[1]), int(a.shape[0])], "bytes": len(blob)}


def worldcover_share():
    """نسبة الفئات النباتية من WorldCover على الإطار نفسه، بقراءة COG عن بُعد."""
    with rasterio.Env(AWS_NO_SIGN_REQUEST="YES"):
        with rasterio.open(WORLDCOVER) as ds:
            win = from_bounds(BBOX[0], BBOX[1], BBOX[2], BBOX[3], ds.transform)
            out_w = 900
            out_h = max(1, int(round(out_w * win.height / win.width)))
            arr = ds.read(1, window=win, out_shape=(out_h, out_w), boundless=True,
                          resampling=rasterio.enums.Resampling.nearest)
    valid = arr[(arr > 0) & (arr <= 100)]
    if valid.size == 0:
        raise RuntimeError("WorldCover: لا بكسلات صالحة على الإطار")
    veg = int(np.isin(valid, VEG_CLASSES).sum())
    share = float(veg / valid.size * 100.0)
    counts = {int(k): int(v) for k, v in zip(*np.unique(valid, return_counts=True))}
    return round(share, 1), {"valid_px": int(valid.size), "veg_px": veg,
                             "classes": counts, "grid": [int(out_w), int(out_h)]}


def run(args=None):
    site, site_ev = site_share()
    ref, ref_ev = worldcover_share()
    os.makedirs(FIX, exist_ok=True)
    fixture = os.path.join(FIX, "b3_mansoura_2025-07.json")
    with open(fixture, "w", encoding="utf-8") as f:
        json.dump({"bbox": BBOX, "month": MONTH, "threshold": NDVI_THRESHOLD,
                   "site_share_pct": site, "site_evidence": site_ev,
                   "worldcover_share_pct": ref, "worldcover_evidence": ref_ev,
                   "worldcover_release": "2021", "note": "WorldCover 2021 مقابل قياس 2025: التغيّر الحقيقي داخل الفرق"},
                  f, ensure_ascii=False, indent=1)
    return {
        "expected": {"vegetated_share_pct": ref},
        "measured": {"vegetated_share_pct": site},
        "tolerance_kind": "abs",
        "tolerance_value": 3.0,
        "fixtures": [os.path.relpath(fixture, ROOT)],
        "evidence": {
            "site": site_ev,
            "worldcover": ref_ev,
            "definition_site": "NDVI >= %.2f من صورة الـWorker الحيّة، يوليو ٢٠٢٥" % NDVI_THRESHOLD,
            "definition_expected": "فئات WorldCover النباتية من البكسلات الصالحة، إصدار ٢٠٢١",
            "caveat": "الإصداران مختلفان (٢٠٢١ مقابل ٢٠٢٥)، فالتغيّر الحقيقي في الغطاء يدخل الفرق",
            "worker": WORKER,
        },
    }
