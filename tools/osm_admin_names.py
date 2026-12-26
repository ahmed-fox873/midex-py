#!/usr/bin/env python3
"""Province names in Arabic, from the same PBF the boundary came from.

GeoNames has 499 Arabic admin names in the whole world and no Gauteng; Overture's
divisions carry only a primary name. The boundary relations in an OSM extract do
carry `name:ar`, and they come from the same snapshot as the geometry, so the name
and the shape cannot disagree.

    python3 tools/osm_admin_names.py ZA /tmp/za.osm.pbf
    python3 tools/osm_admin_names.py KE /tmp/ke.osm.pbf

Writes/merges data/ar-admin.json: {normalised Arabic: [latin name, cc, level]}.
A unit with no `name:ar` is left out — the page then shows its Latin name rather
than a transliteration invented here.
"""
import json
import os
import re
import sys

import osmium

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ar-admin.json")


def norm(s):
    s = s.strip()
    s = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", s)
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    s = s.replace("گ", "ج").replace("چ", "ج").replace("پ", "ب").replace("ڤ", "ف").replace("ژ", "ز")
    return re.sub(r"\s+", "", s)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    cc, path = argv[1].upper(), argv[2]
    found = {}

    class H(osmium.SimpleHandler):
        def relation(self, r):
            tags = {t.k: t.v for t in r.tags}
            if tags.get("boundary") != "administrative":
                return
            lvl = tags.get("admin_level", "")
            if lvl not in ("3", "4", "6"):
                return
            # الاسم اللاتيني أولًا: بعض العلاقات تحمل «name» بلغة ثالثة
            # (وجدنا علاقة في لبنان اسمها بالعبرية)، والصف يُعرض لاتينيًا.
            name = tags.get("name:en") or tags.get("name")
            ar = tags.get("name:ar")
            # بلا اسم لاتيني لا يفيد الصف: مفتاحه عربي، وقيمته تُمرَّر إلى
            # المحدّد الجغرافي، فاسم عربي مكانها لا يُرسل ولا يُخترع بديله.
            if not name or not ar or not re.search(r"[A-Za-z]", name):
                return
            k = norm(ar)
            if len(k) < 3:
                return
            found[k] = [name, cc, int(lvl)]

    H().apply_file(path)
    table = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            table = json.load(f)
    before = len(table)
    for k, v in found.items():
        cur = table.get(k)
        if cur is None:
            table[k] = v
        elif cur[1] != v[1]:
            # الاسم نفسه في بلدين: الأول يبقى الصف، والثاني يُحفظ بديلًا
            # (الخانة 6) حتى يستطيع القارئ اختيار بلد الطلب بدل اسم جاره.
            alts = cur[5] if len(cur) > 5 and isinstance(cur[5], list) else []
            if not any(a[1] == v[1] and a[0] == v[0] for a in alts):
                alts.append([v[0], v[1]])
                if len(cur) > 5:
                    cur[5] = alts
                else:
                    cur = cur + [alts]
                table[k] = cur
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(table, f, ensure_ascii=False, separators=(",", ":"))
    print("%s: %d relations with an Arabic name, table %d -> %d keys" % (cc, len(found), before, len(table)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
