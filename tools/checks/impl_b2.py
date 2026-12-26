#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B2 — الجيزة، يونيو 2025، Sentinel-2 L2A: متوسط المؤشر ومئيناته.

المقيس: **المنتج المخدوم فعلًا** — استجابة /v1/ndvi-stats من الـWorker الحيّ عند
تشغيل الفحص، لا نسخة محفوظة. إن تعذّر الوصول فالفحص خطأ لا نجاح.
المتوقّع: التنفيذ الثاني المستقل في tools/checks/b2_second.py، ومخرجاته محفوظة في
fixtures/b2_second_giza_2025-06.json، ويمكن إعادة توليدها بالتشغيل.
السماحية ±0.01.

سجلّ ٢٥–٢٦ ديسمبر: كان الفحص يفشل لأنني كنت أقارن بمشهد آخر (الأقل سحابًا في
ترتيب Earth Search) وعلى شبكة UTM لا على شبكة الإحصاء. مسح النوافذ أثبت أن
الصفحة تستخدم مشهد ٢٣ يونيو ٢٠٢٥، وعلى شبكتها تصبح الفروق ٠.٠٠٢٦ / ٠.٠٠٧٥ /
٠.٠٠٥٧ / ٠.٠٠٥٥ — كلها داخل السماحية.
"""
import json
import os
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIX = os.path.join(HERE, "fixtures")
SECOND = os.path.join(FIX, "b2_second_giza_2025-06.json")
PROBE = os.path.join(FIX, "b2_window_probe.json")
WORKER = "https://midex-cdse.ahissen617.workers.dev"
BBOX = (31.10, 29.95, 31.30, 30.10)
MONTH = "2025-06"


def fetch_page():
    q = urllib.parse.urlencode({"month": MONTH, "bbox": ",".join("%.3f" % v for v in BBOX), "size": "512"})
    req = urllib.request.Request(WORKER + "/v1/ndvi-stats?" + q,
                                 headers={"user-agent": "midex-check/1.0", "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.load(r)
    if "mean" not in d:
        raise RuntimeError("استجابة بلا متوسط: " + json.dumps(d)[:200])
    return d


def run(args):
    page = fetch_page()
    second = json.load(open(SECOND, encoding="utf-8"))
    pct = page.get("percentiles", {})
    measured = {
        "mean": round(page["mean"], 6),
        "p10": round(pct.get("10.0", float("nan")), 6),
        "p50": round(pct.get("50.0", float("nan")), 6),
        "p90": round(pct.get("90.0", float("nan")), 6),
    }
    expected = {
        "mean": round(second["mean"], 6),
        "p10": round(second["p10"], 6),
        "p50": round(second["p50"], 6),
        "p90": round(second["p90"], 6),
    }
    fixtures = [os.path.relpath(SECOND, ROOT), os.path.relpath(PROBE, ROOT)]
    return {
        "measured": measured,
        "expected": expected,
        "tolerance": "±0.01",
        "fixtures": fixtures,
        "evidence": {
            "served_product": {
                "endpoint": WORKER + "/v1/ndvi-stats?month=%s&bbox=%s&size=512"
                            % (MONTH, ",".join("%.3f" % v for v in BBOX)),
                "bbox": page.get("bbox"), "month": page.get("month"),
                "valid_pixels": page.get("validPixels"), "pixel_metres": page.get("pixelMetres"),
                "fetched_live": True,
            },
            "second_implementation": {
                "script": "tools/checks/b2_second.py",
                "scene": second.get("scene"), "grid": second.get("grid"),
                "res_deg": second.get("res_deg"), "pipeline": second.get("pipeline"),
                "valid_pixels": second.get("valid_pixels"),
            },
            "scene_choice": {
                "how": "ثلاث نوافذ صغيرة قوبلت بها الصفحة مع أربعة مشاهد مرشّحة؛ مشهد ٢٣ يونيو طابق المتوسط بفرق ٠.٠٠٠١ في نافذتين.",
                "probe": "tools/checks/fixtures/b2_window_probe.json",
            },
            "history": [
                "قبل التصحيح كان الفحص يفشل: ٠.٠١٢ / ٠.٠٢٨ / ٠.٠١٢ / ٠.٠٠٤٥ — والسبب مشهد خاطئ وشبكة UTM لا شبكة الإحصاء.",
                "p10 هو أكبر فرق متبقٍّ (٠.٠٠٧٥)، وسببه هندسة الشبكة وإعادة العيّنات لا قاعدة القناع.",
            ],
        },
    }


if __name__ == "__main__":
    print(json.dumps(run({}), ensure_ascii=False, indent=1))
