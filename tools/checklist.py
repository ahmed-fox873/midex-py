#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قائمة ١٠٠/١٠٠: كل بند بحالة واحدة من ثلاث، والأولى وحدها تُحتسب.

    runs        يعمل هنا في المتصفح، وله معالج وفحص يمرّ
    delivered   لا يعمل هنا، ويُسلَّم مشروعًا جاهزًا لـ QGIS أو ArcGIS Pro
    not_yet     لا هذا ولا ذاك، والسبب مكتوب

التشغيل:
    python3 tools/checklist.py            # يكتب docs/checklist-100.json و .md ويطبع العدّ
    python3 tools/checklist.py --count     # العدّ فقط

المصادر المعدودة:
  * الفهارس الطيفية: Index Database (idb.uni-trier.de) — ٥١٩ صفًّا في صفحتي
    القائمة، عُدّت يوم ٢٧ ديسمبر ٢٠٢٦ (٣٠٠ + ٢١٩).
  * خوارزميات QGIS: ٣٨٦ خوارزمية موثّقة في دليل 3.40 (331 qgis + 55 gdal).
  * أدوات ArcGIS Pro: «approximately 2,000» في صفحة doc.esri.com، و«over 2,000
    geoprocessing tools in 40 toolboxes» في مدوّنة Esri (٣ يونيو ٢٠٢٤).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, "docs")

IDB_TOTAL = 519
QGIS_ALGS = 386
ARCGIS_TOOLS = 2000

# (المعرّف، القسم، العنوان، الحالة، شرط المرور أو السبب)
ITEMS = [
    # ---------- ١ الفهارس الطيفية ----------
    ("idx.ndvi", "indices", "NDVI — الغطاء النباتي", "runs", "يعمل عبر عامل CDSE، ومعه سطر مصدره"),
    ("idx.savi", "indices", "SAVI — نبات معدَّل للتربة", "delivered", "المعادلة في جدول العامل؛ العرض في المتصفح بعد"),
    ("idx.msavi", "indices", "MSAVI", "delivered", "المعادلة موثّقة؛ العرض بعد"),
    ("idx.osavi", "indices", "OSAVI", "delivered", "المعادلة موثّقة؛ العرض بعد"),
    ("idx.mtvi2", "indices", "MTVI2", "delivered", "ثلاثة نطاقات، المعادلة موثّقة"),
    ("idx.mcari2", "indices", "MCARI2", "delivered", "ثلاثة نطاقات، المعادلة موثّقة"),
    ("idx.mndwi", "indices", "MNDWI — المياه", "delivered", "B03/B11"),
    ("idx.ndbi", "indices", "NDBI — العمران", "delivered", "B11/B08"),
    ("idx.nbr", "indices", "NBR — الحرائق", "delivered", "B08/B12"),
    ("idx.bais2", "indices", "BAIS2 — المساحة المحروقة", "delivered", "خمسة نطاقات"),
    ("idx.ndmi", "indices", "NDMI — رطوبة النبات", "not_yet", "B08/B11 متاحة؛ المعادلة لم تُدقّق بعد"),
    ("idx.ndsi", "indices", "NDSI — الثلج", "not_yet", "مصر لا ثلج فيها؛ لا حالة اختبار حقيقية"),
    ("idx.idb-rest", "indices", "بقية فهارس IDB (" + str(IDB_TOTAL) + " صفًّا)", "not_yet",
     "٥١٩ مؤشرًا موثّقًا؛ المنفَّذ ١٢، والباقي يحتاج نطاقات أو معادلات لم تُدقّق"),

    # ---------- ٢ تحليلات المتجهات في المتصفح ----------
    ("vec.density", "vector", "الكثافة", "runs", "طريقتان متفقان على بيانات حقيقية"),
    ("vec.buffer", "vector", "النطاقات", "runs", "قُرئ من الطلب كما يُكتب"),
    ("vec.nearest", "vector", "أقرب معلم", "runs", "تحقق بمسافة جيوديسية مستقلة"),
    ("vec.count_within", "vector", "عدّ داخل مسافة", "runs", "طريقتان"),
    ("vec.coverage", "vector", "التغطية", "runs", "دوران مسمّيان"),
    ("vec.matrix", "vector", "مصفوفة المسافات", "runs", "طريقتان"),
    ("vec.grid", "vector", "الشبكة", "runs", "خلية معلنة"),
    ("vec.kde", "vector", "كثافة النواة", "runs", "مقارنة بـscipy"),
    ("vec.hotspot", "vector", "Gi* النقاط الساخنة", "runs", "مقارنة بـPySAL esda"),
    ("vec.cluster", "vector", "DBSCAN", "runs", "مقارنة بـsklearn"),
    ("vec.hull", "vector", "المحيط المحدب", "runs", "مساحة تُقارن بمضلّع"),
    ("vec.central", "vector", "المركز المتوسط", "runs", "طريقتان"),
    ("vec.mediancentre", "vector", "الوسيط المكاني", "runs", "Weiszfeld مقابل تحسين شبكي — يتوقف عند اختلافهما"),
    ("vec.ellipse", "vector", "القطع الناقص المعياري", "runs", "قيم ذاتية"),
    ("vec.nnindex", "vector", "مؤشر أقرب جار", "runs", "حافة مصحّحة"),
    ("vec.direction", "vector", "الاتجاه", "runs", "دائرة كاملة لا نصف"),

    # ---------- ٣ ما يُسلَّم مشروعًا ----------
    ("tool.network", "tools", "تحليل شبكة الطرق", "delivered", "qgis:serviceareafromlayer + Service Area"),
    ("tool.watershed", "tools", "المستجمعات المائية", "delivered", "grass:r.watershed + Watershed"),
    ("tool.slope", "tools", "الانحدار من DEM", "delivered", "gdal:slope + Slope"),
    ("tool.viewshed", "tools", "خط النظر (الرادار)", "delivered", "grass:r.viewshed + Viewshed"),
    ("tool.costdistance", "tools", "مسافة التكلفة", "delivered", "grass:r.cost + CostDistance"),
    ("tool.moran", "tools", "موران العالمي", "delivered", "سكربت QGIS + SpatialAutocorrelation"),
    ("tool.lisa", "tools", "LISA", "delivered", "سكربت QGIS + Cluster and Outlier"),
    ("tool.classification", "tools", "التصنيف المراقَب", "delivered", "grass:i.maxlik + TrainMaximumLikelihood"),
    ("tool.interpolation", "tools", "الكريبنج", "delivered", "qgis:idwinterpolation + Kriging"),
    ("tool.suitability", "tools", "الملاءمة الموزونة", "delivered", "rastercalculator + WeightedOverlay"),
    ("tool.zonal", "tools", "إحصاءات المناطق", "delivered", "native:zonalstatisticsfb + ZonalStatisticsAsTable"),
    ("tool.lidar", "tools", "سحابة النقاط", "delivered", "pdal:info + LASDatasetToRaster"),
    ("tool.contour", "tools", "خطوط الكنتور", "delivered", "gdal:contour + Contour"),
    ("tool.qgis-rest", "tools", "بقية خوارزميات QGIS (" + str(QGIS_ALGS) + ")", "not_yet",
     "٣٨٦ موثّقة؛ المسارات المبنيّة ١٣، والباقي بلا قالب بعد"),
    ("tool.arc-rest", "tools", "بقية أدوات ArcGIS Pro (~" + str(ARCGIS_TOOLS) + ")", "not_yet",
     "~٢٠٠٠ أداة؛ المسارات المبنيّة ١٣، والباقي بلا قالب بعد"),

    # ---------- ٤ الذكاء الاصطناعي ----------
    ("ai.understand", "ai", "فهم الطلب بالعربية", "runs", "MX.ai.plan أولًا، والقواعد بديل معلن"),
    ("ai.choose", "ai", "اختيار التحليل", "runs", "يمرّر family؛ وتسمية الأداة من MX.TOOLS"),
    ("ai.repair", "ai", "إصلاح الكود الفاشل", "not_yet", "المصلّح قواعدي (codegen2) لا نموذج"),
    ("ai.explain", "ai", "شرح النتيجة", "not_yet", "لم يُبنَ بعد"),
    ("ai.key", "ai", "المفتاح يبقى في المتصفح", "runs", "localStorage ولا يمرّ بخوادمنا"),

    # ---------- ٥ التصميم ----------
    ("ui.overflow", "design", "لا فيض أفقي عند 320/412/1440", "runs", "scrollWidth == clientWidth مقيسًا"),
    ("ui.fold", "design", "الطلب فوق الطية على كل عرض", "runs", "askTop مقيسًا"),
    ("ui.statement", "design", "سطر يقول ما هو المنتج", "runs", "heroLine في الشاشة الأولى"),
    ("ui.shelf", "design", "رفّ ظاهر بما يُستطاع", "runs", "١٦ شريحة + شريحة المشروع"),
    ("ui.status", "design", "سطر حالة ومصدر هادئ", "runs", "statusline + provenance"),
    ("ui.scale", "design", "مقياس طباعة واحد وإيقاع ثابت", "not_yet", "لم يُدقّق آليًّا بعد"),
    ("ui.labels", "design", "لا تسمية خريطة غير مقروءة", "runs", "أساس هادئ + مرجع Esri؛ OSM يفسد العربية في ليبيا وتشاد"),
    ("ui.controls", "design", "لا عنصر تحكّم افتراضي المتصفح", "not_yet", "select البلد لا يزال افتراضيًّا"),

    # ---------- ٦ الأمن ----------
    ("sec.secrets", "security", "لا سرّ في الحزمة المخدومة", "runs", "فحص الأنماط على البايتات"),
    ("sec.thirdparty-js", "security", "لا JavaScript خارجي", "runs", "كل شيء inline"),
    ("sec.hosts", "security", "كل مضيف خارجي مسمّى بما يُرسل", "runs", "جدول في docs/security-audit.md"),
    ("sec.csp", "security", "سياسة CSP عبر meta", "not_yet", "لم تُطبَّق"),
    ("sec.headers", "security", "حدود الاستضافة الثابتة مكتوبة", "runs", "لا CSP/XFO من GitHub Pages"),
    ("sec.innerhtml", "security", "مسح كل كتابة innerHTML", "not_yet", "١٨ كتابة بلا esc لم تُراجع كلها"),
    ("sec.worker", "security", "سرّ Copernicus خارج المتصفح", "runs", "في عامل Cloudflare فقط"),
    ("sec.rate", "security", "حدّ استهلاك على العامل", "not_yet", "العامل عام بلا حدّ"),

    # ---------- ٧ كل جديد ----------
    ("new.sources", "whatsnew", "مصادر رسمية مسمّاة", "not_yet", "QGIS changelog/NEWS، مستودع الإضافات، Esri what's new"),
    ("new.item", "whatsnew", "كل بند: اسم، سطران، رابط، إصدار، فيديو", "not_yet", ""),
    ("new.states", "whatsnew", "ثلاث حالات صادقة لكل بند", "not_yet", "runs/delivered/not_yet"),
    ("new.job", "whatsnew", "تحديث مجدول لا يدوي", "not_yet", ""),
    ("new.lastchecked", "whatsnew", "التبويب يقول متى فُحص", "not_yet", ""),

    # ---------- ٨ أدوات سمّاها ----------
    ("own.radar", "named", "الرادار: مدى الرؤية من نقطة", "not_yet", "يحتاج DEM وhandler في المتصفح"),
    ("own.sketch", "named", "إكمال الرسم بالتعلم العميق", "not_yet", "قرار التكلفة والاستضافة أولًا"),


    # ---------- ١٠ أسبوع التقسية ----------
    ("hw.surface", "hardening", "كل تحليل وكل مؤشر، سحبًا عشوائيًا على أماكن عشوائية، بلا تكرار في التشغيل", "not_yet",
     "شرط المرور: دورتان كاملتان على السطح بلا فشل واحد"),
    ("hw.widths", "hardening", "كل عرض وكل تكبير وكل مقياس نص", "not_yet",
     "320/360/412/768/1024/1440/1920 · تكبير ٣-١٨ · نص ١٠٠/١٢٥/١٥٠٪: لا فيض ولا تسمية مقصوصة"),
    ("hw.providers", "hardening", "كل مزوّد يُفشل عمدًا، منفردًا ومجتمعًا", "not_yet",
     "بلا صور، بلا حدود، بلا مفتاح ذكاء، بلا شبكة: رفض مسمّى ولا رقم مخترع"),
    ("hw.inputs", "hardening", "كل إدخال خاطئ أو فارغ أو مكتوب بسرعة بخطأ إملائي أو سخيف", "not_yet",
     "لا انهيار؛ جواب مفهوم أو رفض بالاسم"),
    ("hw.external", "hardening", "كل نتيجة تُقارن بتنفيذ خارجي حيث يوجد", "not_yet",
     "shapely/pyproj/numpy/scipy/PySAL/sklearn/ogr — لا مقارنة بمخرجنا نفسه"),
    ("hw.regression", "hardening", "كل فشل يُصلح ويُضاف إلى مجموعة الانحدار ويُعاد التشغيل حتى يمرّ نظيفًا", "not_yet",
     "docs/random-cases.json ينمو ولا يُنقص"),
    ("hw.record", "hardening", "سجل مكتوب: ما فُحص، وما فشل، وما أُصلح، وما لم يُفحص", "not_yet",
     "docs/hardening-log.md في المستودع مع كل بناء"),
    ("hw.performance", "hardening", "تليفون على ٠.٥ ميغابت/ث", "not_yet",
     "الشاشة الأولى قابلة للاستخدام، ولا مشهد كامل يُنزَّل"),
    ("hw.a11y", "hardening", "لوحة المفاتيح وقارئ الشاشة والتباين", "not_yet",
     "كل عنصر يُوصَل باللوحة، وتسميات مقروءة، وتباين AA"),
    ("hw.dates", "hardening", "١٠٠/١٠٠ تُعلن في نهاية الأسبوع لا في نهايته البناء", "not_yet",
     "الأسبوع أول مارس ٢٠٢٧؛ الإعلان بعده"),

    # ---------- ٩ مصدر الصور ----------
    ("pc.stac", "imagery", "بحث STAC بلا اعتماد", "runs", "HTTP 200 على Planetary Computer"),
    ("pc.token", "imagery", "رمز SAS من نقطة عامة", "runs", "HTTP 200، CORS *"),
    ("pc.range", "imagery", "قراءة نافذة مقتطعة", "runs", "HTTP 206، ٦٤ ك.ب في ٠.٨٥ ث"),
    ("pc.inpage", "imagery", "استدعاؤها من الصفحة", "not_yet", "CORS مفتوح؛ الواجهة لم تُبنَ"),
]

SECTIONS = {
    "indices": "الفهارس الطيفية",
    "vector": "تحليلات المتجهات في المتصفح",
    "tools": "ما يُسلَّم مشروعًا لـ QGIS وArcGIS Pro",
    "ai": "الذكاء الاصطناعي",
    "design": "التصميم",
    "security": "الأمن",
    "whatsnew": "تبويب كل جديد",
    "named": "الأدوات التي سمّاها",
    "imagery": "مصدر الصور (Planetary Computer)",
    "hardening": "أسبوع التقسية",
}


def build():
    rows = []
    for iid, sec, title, state, why in ITEMS:
        rows.append({"id": iid, "section": sec, "title": title, "state": state, "note": why})
    counts = {"runs": 0, "delivered": 0, "not_yet": 0}
    by_sec = {}
    for r in rows:
        counts[r["state"]] += 1
        s = by_sec.setdefault(r["section"], {"runs": 0, "delivered": 0, "not_yet": 0})
        s[r["state"]] += 1
    return rows, counts, by_sec


def write():
    rows, counts, by_sec = build()
    total = len(rows)
    doc = {"generated": "2026-12-27", "total": total, "counts": counts,
           "percent_of_100": round(100.0 * counts["runs"] / total, 1),
           "sources": {"indices": "Index Database, idb.uni-trier.de — %d rows counted 2026-12-27" % IDB_TOTAL,
                       "qgis": "%d documented algorithms (QGIS 3.40 docs)" % QGIS_ALGS,
                       "arcgis": "approximately 2,000 geoprocessing tools (doc.esri.com; Esri blog 2024-06-03)"},
           "sections": {k: {"title": SECTIONS[k], "counts": v,
                            "total": v["runs"] + v["delivered"] + v["not_yet"]} for k, v in by_sec.items()},
           "items": rows}
    os.makedirs(DOCS, exist_ok=True)
    json.dump(doc, open(os.path.join(DOCS, "checklist-100.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = ["# ١٠٠/١٠٠ — قائمة معدودة", "",
         "بُني: ٢٧ ديسمبر ٢٠٢٦ · المصدر المعدود لكل قسم مذكور أدناه.",
         "", "الحالات: **runs** يعمل هنا بفحص يمرّ · **delivered** يُسلَّم مشروعًا · **not_yet** لا، والسبب مكتوب.",
         "", "**%d بندًا: %d يعمل · %d يُسلَّم · %d ليس بعد — %.1f%%**" % (total, counts["runs"], counts["delivered"], counts["not_yet"], doc["percent_of_100"]),
         "", "## العدّ بالأقسام", "", "| القسم | يعمل | يُسلَّم | ليس بعد | المجموع |", "|---|---|---|---|---|"]
    for k, v in by_sec.items():
        L.append("| %s | %d | %d | %d | %d |" % (SECTIONS[k], v["runs"], v["delivered"], v["not_yet"], v["runs"] + v["delivered"] + v["not_yet"]))
    L.append("")
    for k, v in by_sec.items():
        L.append("## " + SECTIONS[k])
        L.append("")
        for r in rows:
            if r["section"] != k:
                continue
            mark = {"runs": "✅ يعمل", "delivered": "📦 مشروع", "not_yet": "⛔ ليس بعد"}[r["state"]]
            L.append("- %s — %s%s" % (mark, r["title"], ("  · " + r["note"]) if r["note"] else ""))
        L.append("")
    open(os.path.join(DOCS, "checklist-100.md"), "w", encoding="utf-8").write("\n".join(L))
    return doc


if __name__ == "__main__":
    d = write()
    c = d["counts"]
    print("total %d · runs %d · delivered %d · not_yet %d · %.1f%%" % (d["total"], c["runs"], c["delivered"], c["not_yet"], d["percent_of_100"]))
    if "--count" not in sys.argv:
        for k, v in d["sections"].items():
            print("  %-10s runs %2d · delivered %2d · not_yet %2d" % (k, v["counts"]["runs"], v["counts"]["delivered"], v["counts"]["not_yet"]))
