#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""حارس أسماء الخريطة: لا يظهر على هذا الموقع اسم «إسرائيل» ولا «Jerusalem».

يُفحص البناء المخدوم (publish/index.html) لا المصدر: ما يراه الزائر هو ما يُفحص.
ثلاثة شروط، وكل واحد يفشل البناء:

  1. لا سلسلة محرّمة في البناء: Israel / Jerusalem / إسرائيل (بأي حالة أحرف).
  2. لا طبقة تسميات من مزوّد خارجي: كل بند في BASEMAPS بلا `ref`، ولا مضيف
     بلاطات معروف بتسمية إنجليزية للأرض (arcgisonline reference، tile.openstreetmap).
  3. جدول الأسماء العربية فيه «فلسطين» ولا مدخل للكيان المحرّم.

التشغيل: python3 tools/labelcheck.py [--quiet]
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BUILD = os.path.join(os.path.dirname(ROOT), "publish", "index.html")

FORBIDDEN = ["israel", "jerusalem", "إسرائيل"]
# مضيفو بلاطات يكتبون أسماء إنجليزية للأرض ولا يمكن ضبطها
LABEL_HOSTS = ["world_light_gray_reference", "world_street_map", "tile.openstreetmap.org"]


def check_html(html):
    """يرجع قائمة المخالفات في نصّ البناء (سلسلة)، لا في ملف."""
    low = html.lower()
    bad = []
    for w in FORBIDDEN:
        if w.lower() in low:
            for m in re.finditer(re.escape(w.lower()), low):
                bad.append("%s at %d: ...%s..." % (w, m.start(), html[max(0, m.start() - 60):m.start() + 40].replace("\n", " ")))
    for h in LABEL_HOSTS:
        if h in low:
            bad.append("label host in build: " + h)
    if "فلسطين" not in html:
        bad.append("فلسطين missing from the country label table")
    return bad


def main():
    quiet = "--quiet" in sys.argv
    if not os.path.exists(BUILD):
        print("labelcheck: no build at " + BUILD)
        return 2
    html = open(BUILD, encoding="utf-8", errors="replace").read()
    bad = check_html(html)
    if bad:
        print("LABELCHECK FAILED")
        for b in bad[:12]:
            print("  " + b)
        return 1
    if not quiet:
        print("labelcheck: PASSED — no forbidden country name, no third-party label layer, فلسطين present")
    return 0


if __name__ == "__main__":
    sys.exit(main())
