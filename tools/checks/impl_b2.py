#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B2 — الجيزة، يونيو 2025، Sentinel-2 L2A: متوسط المؤشر ومئيناته.

المعلوم: تنفيذ ثانٍ مخزّن على نفس المشهد، وواجهة إحصاء Copernicus. السماحية ±0.01.

ما هنا:
  * استجابة الـWorker الحقيقية المخزّنة (أُخذت ٢٥ ديسمبر ١٢:٣٤ من
    /v1/ndvi-stats، bbox 31.10,29.95,31.30,30.10، month=2025-06) — هذه «واجهة
    إحصاء Copernicus» كما تصل الصفحة.
  * تنفيذ ثانٍ مستقل: مشهد Sentinel-2 L2A من Earth Search (COG عام)، يُقرأ
    بـrasterio، ويُحسب NDVI بـnumpy على شبكة الـWorker نفسها (512×384)، بقناع
    SCL في {1,3,8,9,10}.
  * الفحص يقارن رقم الصفحة برقم التنفيذ الثاني. لا يجمّل: إن اختلفا يُقال الاختلاف.

نتيجة ٢٥ ديسمبر: لم ينجح. الفرق في المتوسط ٠.٠١٢ والمئين ١٠ ٠.٠٢٨ — أكبر من
السماحية. الفرق ليس في الصيغة (NDVI=(NIR−RED)/(NIR+RED) في الاثنين) بل في
اختيار المشهد/البكسل: CDSE يركّب شهريًا بـleastCC على مشاهده، والتنفيذ الثاني
على مشهد واحد من Earth Search.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIX = os.path.join(HERE, "fixtures")
WORKER = os.path.join(FIX, "b2_worker_giza_2025-06.json")
SECOND = os.path.join(FIX, "b2_second_giza_2025-06.json")


def run(args):
    w = json.load(open(WORKER, encoding="utf-8"))
    s = json.load(open(SECOND, encoding="utf-8"))
    pct = w["percentiles"]
    measured = {
        "mean": round(w["mean"], 6),
        "p10": round(pct["10.0"], 6),
        "p50": round(pct["50.0"], 6),
        "p90": round(pct["90.0"], 6),
    }
    expected = {
        "mean": round(s["mean"], 6),
        "p10": round(s["p10"], 6),
        "p50": round(s["p50"], 6),
        "p90": round(s["p90"], 6),
    }
    return {
        "measured": measured,
        "expected": expected,
        "tolerance": "±0.01",
        "evidence": {
            "worker_response": {
                "file": "tools/checks/fixtures/b2_worker_giza_2025-06.json",
                "bbox": w.get("bbox"), "month": w.get("month"),
                "valid_pixels": w.get("validPixels"), "pixel_metres": w.get("pixelMetres"),
                "endpoint": "GET /v1/ndvi-stats?month=2025-06&bbox=31.10,29.95,31.30,30.10&size=512",
            },
            "second_implementation": {
                "file": "tools/checks/fixtures/b2_second_giza_2025-06.json",
                "scene": s.get("scene"), "grid": s.get("grid"), "pipeline": s.get("pipeline"),
                "valid_pixels": s.get("valid_pixels"),
            },
            "diagnosis": [
                "الصيغة واحدة في الاثنين: (NIR-RED)/(NIR+RED) مع قناع SCL {1,3,8,9,10}.",
                "الـWorker يطلب mosaickingOrder=leastCC على شهر كامل؛ التنفيذ الثاني مشهد واحد.",
                "على مشهد ٢٣ يونيو ٢٠٢٥ يقترب المتوسط (٠.١٦٨ مقابل ٠.١٦٦) وتبقى المئينات بعيدة.",
                "لا يُعدّ NDVI جاهزًا حتى ينجح هذا الفحص على استجابة حقيقية.",
            ],
        },
        "fixtures": [os.path.relpath(WORKER, ROOT), os.path.relpath(SECOND, ROOT)],
    }


if __name__ == "__main__":
    print(json.dumps(run({}), ensure_ascii=False, indent=1))
