#!/usr/bin/env python3
"""Build a per-country place-count extract from Overture Maps Places.

Why this exists
---------------
The site used to ask an Overpass mirror for every point count. Mirrors go down,
rate-limit and answer with empty bodies, so a count could fail for reasons that
had nothing to do with the place. Overture publishes places as Parquet on a
public S3 bucket, monthly, under CDLA-Permissive-2.0 / Apache-2.0 (no OSM data
in the places theme, no share-alike). We read it once per country at build time
and ship a small JSON the page reads with no request at all.

Rules this script keeps (owner's conditions, 24 Dec 2026)
---------------------------------------------------------
1. Exact documented labels only, never substrings. `taxonomy.primary` is matched
   by equality; a label that is not in MAP is never counted.
2. The release is pinned here and printed into the output, so a number can never
   change without the page saying which release it came from.
3. One lean JSON per country, loaded only when that country is asked for.
4. OSM stays for roads, landuse, boundary geometry and for Egypt; this file is a
   second source, and the page names whichever one it used.
5. Regenerable by anyone: `python3 tools/overture_extract.py EGY` needs DuckDB
   and nothing else. No key, no account, no quota.

Usage
-----
    python3 tools/overture_extract.py EGY [KEN NGA ...]
    python3 tools/overture_extract.py --list

Output: data/places/<ISO3>.json

Schema of the output
--------------------
    {
      "release": "2026-12-16.0",       # pinned
      "iso3": "EGY", "cell": 0.1,      # cell size in degrees
      "bbox": [w, s, e, n],            # the rectangle the extract covers
      "fkeys": ["pharmacy", ...],      # feature keys, in count-array order
      "labels": {"pharmacy": ["pharmacy"], ...},   # exact labels used
      "cells": {"30.0,31.2": [12, 0, 3, ...], ...},# counts aligned to fkeys
      "totals": {"pharmacy": 6548, ...},
      "unmapped": ["clinic", ...]      # site features with no exact label
    }

A cell key is "lon,lat" at the cell's south-west corner, rounded to 1 decimal.
A frame's count is the sum of the cells whose centres fall inside it. That is a
count, not a distance analysis: proximity ("within 400 m of each school") still
needs points and stays on OSM.
"""

import json
import os
import sys
import time

RELEASE = "2026-12-16.0"
BUCKET = ("s3://overturemaps-us-west-2/release/%s/theme=places/type=place/*" % RELEASE)
CELL = 0.005
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "places")

# Exact `taxonomy.primary` labels per site feature. Measured against the release
# above inside Egypt's rectangle; a label that never appears is reported in
# `unmapped` rather than guessed. Leaf labels only: `gym` is a child of
# `sport_or_fitness_facility`, `roman_catholic_place_of_worship` a child of
# `christian_place_of_worship`, so each feature lists the leaves it means.
MAP = {
    "school":        ["school"],
    "university":    ["college_university"],
    "kindergarten":  ["preschool"],
    "library":       ["library"],
    "pharmacy":      ["pharmacy"],
    "hospital":      ["hospital"],
    "dentist":       ["dental_clinic"],
    "vet":           ["veterinarian"],
    "mosque":        ["muslim_place_of_worship"],
    "church":        ["christian_place_of_worship", "roman_catholic_place_of_worship",
                      "protestant_place_of_worship", "pentecostal_place_of_worship"],
    "restaurant":    ["restaurant"],
    "cafe":          ["cafe", "coffee_shop"],
    "bakery":        ["bakery"],
    "bank":          ["bank"],
    "atm":           ["atm"],
    "fuel":          ["gas_station"],
    "supermarket":   ["grocery_store"],
    "mall":          ["shopping_mall"],
    "park":          ["park"],
    "playground":    ["playground"],
    "sports":        ["sport_or_fitness_facility"],
    "gym":           ["gym"],
    "bus_stop":      ["bus_station"],
    "metro":         ["train_station"],
    "parking":       ["parking"],
    "police":        ["police_station"],
    "fire_station":  ["fire_station"],
    "post":          ["post_office"],
    "government":    ["government_office"],
}

# Site features with no exact label in this release: kept visible, never guessed.
NO_EXACT_LABEL = {
    "clinic": "no `medical_clinic` primary in this release; only specific clinics (dental, pediatric, vision)",
    "charging": "no EV charging primary label present in the measured rectangle",
}

# Country rectangles. w, s, e, n. These are the build-time frames, deliberately a
# little larger than the country so a place near a border is not dropped; the
# page only sums cells inside the frame the reader asked for.
COUNTRIES = {
    "EGY": ("مصر",          [24.6, 22.0, 36.9, 31.7]),
    "KEN": ("كينيا",        [33.9, -4.9, 41.9, 5.5]),
    "NGA": ("نيجيريا",      [2.6, 4.2, 14.7, 13.9]),
    "ZAF": ("جنوب أفريقيا", [16.4, -34.9, 32.9, -22.1]),
    "MAR": ("المغرب",       [-13.2, 27.6, -0.9, 35.9]),
    "DZA": ("الجزائر",      [-8.7, 18.9, 12.0, 37.1]),
    "TUN": ("تونس",         [7.4, 30.2, 11.6, 37.6]),
    "SDN": ("السودان",      [21.8, 8.6, 38.6, 22.2]),
    "ETH": ("إثيوبيا",      [32.9, 3.4, 48.0, 14.9]),
    "GHA": ("غانا",         [-3.3, 4.7, 1.2, 11.2]),
    "TZA": ("تنزانيا",      [29.3, -11.8, 40.5, -0.9]),
    "UGA": ("أوغندا",       [29.5, -1.5, 35.1, 4.3]),
    "SEN": ("السنغال",      [-17.6, 12.3, -11.3, 16.7]),
    "ZWE": ("زيمبابوي",     [25.2, -22.5, 33.1, -15.6]),
    "MOZ": ("موزمبيق",      [30.2, -26.9, 40.9, -10.4]),
    "SAU": ("السعودية",     [34.5, 16.3, 55.7, 32.2]),
    "IND": ("الهند",        [68.1, 6.7, 97.4, 35.5]),
    "IDN": ("إندونيسيا",    [95.0, -11.0, 141.0, 6.1]),
    "TUR": ("تركيا",        [25.6, 35.8, 44.8, 42.1]),
    "PAK": ("باكستان",      [60.9, 23.7, 77.8, 37.1]),
    "BGD": ("بنغلاديش",     [88.0, 20.7, 92.7, 26.6]),
    "PHL": ("الفلبين",      [116.9, 4.6, 126.6, 21.1]),
    "VNM": ("فيتنام",       [102.1, 8.2, 109.5, 23.4]),
    "THA": ("تايلاند",      [97.3, 5.6, 105.6, 20.5]),
    "IRN": ("إيران",        [44.0, 25.1, 63.3, 39.8]),
    "IRQ": ("العراق",       [38.8, 29.1, 48.6, 37.4]),
    "JOR": ("الأردن",       [34.9, 29.2, 39.3, 33.4]),
    "LBN": ("لبنان",        [35.1, 33.0, 36.6, 34.7]),
    "MYS": ("ماليزيا",      [99.6, 0.9, 119.3, 7.4]),
    "CHN": ("الصين",        [73.5, 18.2, 134.8, 53.6]),
}


def connect():
    import duckdb
    c = duckdb.connect()
    c.execute("INSTALL httpfs")
    c.execute("LOAD httpfs")
    c.execute("SET s3_region='us-west-2'")
    return c


def cell_for(bbox):
    """حجم الخلية بحسب مساحة البلد: ٠.٠٠٥° (≈٥٥٠ م) للبلدان الصغيرة والمتوسطة،
    و٠.٠٢° (≈٢.٢ كم) لما يزيد على ٢٥ درجة مربعة، وإلا صار ملف الصين عشرات
    الميغابايت على تليفون. الحجم مكتوب في الملف، والصفحة تقرأه ولا تفترضه."""
    w, s, e, n = bbox
    deg2 = (e - w) * (n - s)
    if deg2 <= 150:
        return 0.005          # ≈ ٥٥٠ م: مصر وكينيا ولبنان…
    if deg2 <= 800:
        return 0.02           # ≈ ٢.٢ كم: السعودية، تركيا، المغرب…
    return 0.05               # ≈ ٥.٥ كم: الهند، الصين، الجزائر — وإلا صار الملف ميغابايتات


def build(c, iso3):
    name, bbox = COUNTRIES[iso3]
    global CELL
    CELL = cell_for(bbox)
    w, s, e, n = bbox
    where = "bbox.xmin BETWEEN %s AND %s AND bbox.ymin BETWEEN %s AND %s" % (w, e, s, n)
    label_to_feature = {}
    for feat, labels in MAP.items():
        for lab in labels:
            label_to_feature[lab] = feat
    inlist = ",".join("'%s'" % lab for lab in sorted(label_to_feature))

    t0 = time.time()
    rows = c.execute("""
        SELECT floor(bbox.xmin/%f)*%f AS lon, floor(bbox.ymin/%f)*%f AS lat,
               taxonomy.primary AS label, count(*) AS n
        FROM read_parquet('%s', hive_partitioning=1)
        WHERE %s AND taxonomy.primary IN (%s)
        GROUP BY 1,2,3
    """ % (CELL, CELL, CELL, CELL, BUCKET, where, inlist)).fetchall()

    # عدد المنازل العشرية في مفتاح الخلية يتبع حجمها، وإلا انطوت خلايا ٠.٠٢°
    # إلى مفاتيح ٠.١° فصار الحجم الكبير نفسه حجم الصغير (١١٨١ خلية في الحالتين).
    dec = 2 if CELL >= 0.01 else 3
    fmt = "%." + str(dec) + "f,%. " + str(dec) + "f"
    fmt = fmt.replace("%. ", "%.")
    fkeys = list(MAP.keys())
    idx = {k: i for i, k in enumerate(fkeys)}
    cells = {}
    totals = {k: 0 for k in fkeys}
    for lon, lat, label, n in rows:
        feat = label_to_feature[label]
        key = fmt % (lon, lat)
        arr = cells.get(key)
        if arr is None:
            arr = cells[key] = {}
        arr[idx[feat]] = arr.get(idx[feat], 0) + n
        totals[feat] += n

    out = {
        "release": RELEASE,
        "iso3": iso3,
        "country": name,
        "cell": CELL,
        "bbox": bbox,
        "fkeys": fkeys,
        "labels": MAP,
        "cells": cells,
        "totals": totals,
        "unmapped": NO_EXACT_LABEL,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": "Overture Maps Foundation, places theme, release " + RELEASE,
        "licence": "CDLA-Permissive-2.0 / Apache-2.0",
        "secs": round(time.time() - t0, 1),
    }
    # حجم الملف يُضبط بعدّ الخلايا لا بمساحة البلد: تُبنى بأدق شبكة ثم تُدمج
    # خلاياها ضِعفًا حتى تنزل تحت السقف. بلد كثيف السكان (تايلاند) أعطى ٤.٩ م.ب
    # على شبكة ٥٥٠ م، وهو أكثر من أن يُحمَّل على تليفون.
    MAX_CELLS = 60000
    while len(cells) > MAX_CELLS:
        step = CELL * 2
        merged = {}
        for key, arr in cells.items():
            lon, lat = key.split(",")
            lon = float(lon); lat = float(lat)
            k2 = ("%." + str(3 if step < 0.01 else 2) + "f,%." + str(3 if step < 0.01 else 2) + "f") % (
                (lon // step) * step, (lat // step) * step)
            tgt = merged.get(k2)
            if tgt is None:
                tgt = merged[k2] = {}
            for i, n in arr.items():
                tgt[i] = tgt.get(i, 0) + n
        cells = merged
        CELL = step

    # ترميز مضغوط: الخلية تحمل أزواج (فهرس النوع، العدد) لما هو غير صفري فقط.
    # الأصفار لكل نوع في كل خلية كانت تُضاعف الملف بلا معلومة.
    packed = {}
    for key, arr in cells.items():
        flat = []
        for i in sorted(arr):
            flat.append(i)
            flat.append(arr[i])
        packed[key] = flat
    cells = packed

    # الخلايا المكتوبة هي المضغوطة بعد الدمج، لا الأصلية: `out` بُني قبل الدمج
    # فكان يكتب قاموسًا كاملًا، فقُرئ لاحقًا كأزواج وأعطى القاهرة ٠.
    out["cells"] = cells
    out["cell"] = CELL

    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, iso3.lower() + ".json")
    # مقارنة بالإصدار السابق قبل القبول: إصدار جديد يخفض نوعًا أكثر من ١٠٪ ليس
    # رقمًا يُقبل صامتًا، بل شيء يُبلَّغ عنه. (Overture نقل ٢١٠٨ تصنيفات في ديسمبر.)
    prev_path = path
    if os.path.exists(prev_path):
        try:
            with open(prev_path, encoding="utf-8") as f:
                prev = json.load(f)
            if prev.get("release") and prev["release"] != RELEASE:
                for k, v in (prev.get("totals") or {}).items():
                    now = totals.get(k, 0)
                    if v >= 50:
                        d = (now - v) / float(v)
                        if abs(d) > 0.10:
                            print("   CHANGE %s: %d -> %d (%+.1f%%) between %s and %s"
                                  % (k, v, now, d * 100, prev["release"], RELEASE), flush=True)
        except Exception as e:
            print("   (previous extract unreadable: %s)" % e)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    size = os.path.getsize(path)
    print("%s %-14s cells=%6d bytes=%8d (%.1f KB) pharmacy=%d mosque=%d school=%d  %ss"
          % (iso3, name, len(cells), size, size / 1024.0,
             totals["pharmacy"], totals["mosque"], totals["school"], out["secs"]), flush=True)
    empty = [k for k in fkeys if totals[k] == 0]
    if empty:
        print("   zero everywhere:", ", ".join(empty))
    return path


def write_index():
    """فهرس البلدان المتاحة: تقرأه الصفحة لتعرف أي ملف يخصّ المكان المسؤول عنه."""
    os.makedirs(OUT_DIR, exist_ok=True)
    countries = []
    for fn in sorted(os.listdir(OUT_DIR)):
        if not fn.endswith(".json") or fn == "index.json":
            continue
        with open(os.path.join(OUT_DIR, fn), encoding="utf-8") as f:
            j = json.load(f)
        countries.append({"iso3": j["iso3"], "country": j.get("country", ""), "bbox": j["bbox"],
                          "cell": j["cell"], "file": fn, "release": j["release"],
                          "bytes": os.path.getsize(os.path.join(OUT_DIR, fn)),
                          "totals": j.get("totals", {})})
    idx = {"release": RELEASE, "countries": countries,
           "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    path = os.path.join(OUT_DIR, "index.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, separators=(",", ":"))
    print("index: %d countries, %d bytes" % (len(countries), os.path.getsize(path)))
    return path


def main(argv):
    if "--list" in argv:
        for iso, (name, bbox) in COUNTRIES.items():
            print(iso, name, bbox)
        return 0
    isos = [a.upper() for a in argv[1:] if not a.startswith("-")]
    if not isos:
        print(__doc__)
        return 2
    c = connect()
    for iso in isos:
        if iso not in COUNTRIES:
            print("unknown country", iso, "(see --list)")
            continue
        build(c, iso)
    write_index()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
