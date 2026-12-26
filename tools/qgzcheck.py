#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص ملف مشروع QGIS (.qgz) بلا QGIS: البنية والطبقات والإسقاط والمسارات.

لا يقول هذا إن QGIS يفتح الملف — لا يوجد QGIS هنا. يقول ما يمكن إثباته من الملف
نفسه: أن الـXML سليم، وأن كل طبقة في شجرة المشروع لها عنصر maplayer، وأن كل
datasource يشير إلى ملف موجود داخل الحزمة، وأن إسقاط المشروع معرّف، وأن كل طبقة
تحمل هندسة ونمطًا.

    python3 tools/qgzcheck.py FILE.qgz
"""
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET


def main(path):
    bad, notes = [], []
    try:
        z = zipfile.ZipFile(path)
    except Exception as exc:
        print("not a zip: %s" % exc)
        return 1
    names = z.namelist()
    qgs = [n for n in names if n.endswith(".qgs")]
    if not qgs:
        bad.append("no .qgs inside the archive")
        qgs = []
    notes.append("entries: %d (%s)" % (len(names), ", ".join(names[:6])))
    if qgs:
        raw = z.read(qgs[0]).decode("utf-8", "replace")
        try:
            root = ET.fromstring(raw.encode("utf-8"))
        except Exception as exc:
            bad.append("XML not well-formed: %s" % exc)
            root = None
        if root is not None:
            notes.append("root tag: %s version=%s" % (root.tag, root.get("version")))
            tree_ids = [e.get("id") for e in root.iter("layer-tree-layer")]
            layer_ids = [e.findtext("id") for e in root.iter("maplayer")]
            notes.append("layer-tree ids: %d · maplayer ids: %d" % (len(tree_ids), len(layer_ids)))
            if not layer_ids:
                bad.append("no maplayer elements")
            for tid in tree_ids:
                if tid not in layer_ids:
                    bad.append("tree id %s has no maplayer" % tid)
            for lid in layer_ids:
                if lid not in tree_ids:
                    bad.append("maplayer %s is not in the layer tree" % lid)
            # datasource files must exist inside the archive
            for ml in root.iter("maplayer"):
                ds = (ml.findtext("datasource") or "").strip()
                lid = ml.findtext("id")
                if not ds:
                    bad.append("layer %s has no datasource" % lid)
                    continue
                rel = ds.lstrip("./").split("|")[0]
                if rel.startswith("data/") or rel.endswith((".geojson", ".shp", ".gpkg")):
                    if rel not in names:
                        bad.append("layer %s datasource %s is not in the archive" % (lid, rel))
                if ml.get("type") == "vector" and not ml.get("geometry"):
                    bad.append("layer %s has no geometry type" % lid)
                if ml.find("renderer-v2") is None:
                    bad.append("layer %s has no renderer" % lid)
                srs = ml.find("srs/spatialrefsys/authid")
                if srs is None or not (srs.text or "").startswith("EPSG:"):
                    bad.append("layer %s has no EPSG authid" % lid)
            pcrs = root.findtext("projectCrs/spatialrefsys/authid")
            notes.append("project CRS: %s" % pcrs)
            if not pcrs:
                bad.append("project has no CRS")
            ext = root.find("mapcanvas/extent")
            if ext is None:
                bad.append("map canvas has no extent")
            else:
                x0, x1 = float(ext.findtext("xmin")), float(ext.findtext("xmax"))
                if abs(x1 - x0) < 1:
                    bad.append("map canvas extent is degenerate: %s..%s" % (x0, x1))
        # a model, if present, must be JSON
        for n in names:
            if n.endswith(".model3"):
                try:
                    m = json.loads(z.read(n).decode("utf-8"))
                    notes.append("model %s: %s" % (n, m.get("name", "?")))
                except Exception as exc:
                    bad.append("model %s is not JSON: %s" % (n, exc))
    print("\n".join("  " + n for n in notes))
    if bad:
        print("QGIS PROJECT: FAILED")
        for b in bad:
            print("  ! " + b)
        return 1
    print("QGIS PROJECT: structure OK (not opened in QGIS — QGIS is not installed here)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/proj/midex-slope-maadi.qgz"))
