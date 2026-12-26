#!/usr/bin/env python3
"""Rewrite every extract in one cell format: flat (index, count) pairs.

Three formats accumulated while the writer changed — full arrays, dicts, pairs —
and the page read one of them, so numbers fell by two thirds while the data was
intact. One format, written here, checked by summing the cells against each
file's own totals.

    python3 tools/overture_normalise.py
"""
import json
import os
import sys

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "places")


def pairs(j):
    nf = len(j.get("fkeys") or [])
    out = {}
    for k, v in j["cells"].items():
        if isinstance(v, dict):
            d = {int(i): n for i, n in v.items() if n}
        elif len(v) == nf and nf:
            d = {i: n for i, n in enumerate(v) if n}
        else:
            d = {int(a): b for a, b in zip(v[0::2], v[1::2]) if b}
        out[k] = [x for i in sorted(d) for x in (i, d[i])]
    j["cells"] = out
    return j


def main():
    bad = 0
    for fn in sorted(os.listdir(DIR)):
        if not fn.endswith(".json") or fn == "index.json":
            continue
        path = os.path.join(DIR, fn)
        with open(path, encoding="utf-8") as f:
            j = json.load(f)
        j = pairs(j)
        # التحقق قبل الكتابة: مجموع الخلايا يساوي المجاميع المسجّلة
        fk = j["fkeys"]
        sums = {i: 0 for i in range(len(fk))}
        for v in j["cells"].values():
            for a, b in zip(v[0::2], v[1::2]):
                sums[a] += b
        diff = [(f, j["totals"].get(f, 0), sums[i]) for i, f in enumerate(fk) if j["totals"].get(f, 0) != sums[i]]
        if diff:
            bad += 1
            print("%-4s MISMATCH %s" % (j["iso3"], diff[:3]))
            continue
        with open(path, "w", encoding="utf-8") as f:
            json.dump(j, f, ensure_ascii=False, separators=(",", ":"))
        print("%-4s ok  cell %-5s cells %6d  %6.1f KB" % (j["iso3"], j["cell"], len(j["cells"]), os.path.getsize(path) / 1024.0))
    print("mismatched files:", bad)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
