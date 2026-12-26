#!/usr/bin/env python3
"""Coarsen an extract's grid until the file fits a phone, without re-querying.

Same counts, bigger cells: cells are merged 2×2, 4×4, … until the file is under
the cap. The cell size is written back into the file, and the page reads it from
there, so nothing on the page has to know this happened.

    python3 tools/overture_rebin.py            # every file over the cap
    python3 tools/overture_rebin.py ind tha    # named ones only
"""
import json
import os
import sys

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "places")
MAX_BYTES = 1100 * 1024


def rebin(j):
    cell = j["cell"]
    nf = len(j.get("fkeys") or [])
    def as_dict(v):
        if isinstance(v, dict):
            return {int(i): n for i, n in v.items()}
        if len(v) and isinstance(v[0], dict):
            return {int(d["i"]): d["n"] for d in v}
        # مصفوفة كاملة بطول fkeys: الفهرس هو الموضع. قراءتها كأزواج (فهرس، عدد)
        # أتلفت نسخًا سابقة: القاهرة صارت ٤٦٤ بدل ١٨٧٣، وكينيا ١٣٢ بدل ٦٠٧.
        if nf and len(v) == nf:
            return {i: n for i, n in enumerate(v) if n}
        return {int(i): n for i, n in zip(v[0::2], v[1::2])}
    cells = {k: as_dict(v) for k, v in j["cells"].items()}
    while len(json.dumps(j, separators=(",", ":")).encode()) > MAX_BYTES and cell < 0.32:
        step = cell * 2
        dec = 3 if step < 0.01 else 2
        fmt = "%." + str(dec) + "f"
        merged = {}
        for key, arr in cells.items():
            lon, lat = key.split(",")
            k2 = fmt % ((float(lon) // step) * step) + "," + fmt % ((float(lat) // step) * step)
            tgt = merged.get(k2)
            if tgt is None:
                tgt = merged[k2] = {}
            for i, n in arr.items():
                tgt[i] = tgt.get(i, 0) + n
        cells = merged
        cell = step
        j["cell"] = round(cell, 4)
        j["cells"] = {k: [x for i in sorted(v) for x in (i, v[i])] for k, v in cells.items()}
    return j


def main(argv):
    want = [a.lower() for a in argv[1:]]
    for fn in sorted(os.listdir(DIR)):
        if not fn.endswith(".json") or fn == "index.json":
            continue
        path = os.path.join(DIR, fn)
        if want and fn[:-5] not in want:
            continue
        if not want and os.path.getsize(path) <= MAX_BYTES:
            continue
        with open(path, encoding="utf-8") as f:
            j = json.load(f)
        before = os.path.getsize(path)
        j = rebin(j)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(j, f, ensure_ascii=False, separators=(",", ":"))
        after = os.path.getsize(path)
        print("%-4s cell %-6s %6d -> %6d cells   %7.1f KB -> %6.1f KB"
              % (j["iso3"], j["cell"], 0, len(j["cells"]), before / 1024.0, after / 1024.0))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
