#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""كل المراجع الخارجية في نداء واحد. يخرج بغير صفر إن سقط أي فحص.

    python3 tools/refcheck-all.py
"""
import subprocess, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
SUITE = [
    ("refcheck.py", "محيط، عدّ، مركز متوسط، وسيط، قطع ناقص — shapely/pyproj/numpy/scipy"),
    ("refcheck-gistar.py", "Gi* — PySAL esda.G_Local"),
    ("refcheck-dbscan.py", "DBSCAN — sklearn.cluster.DBSCAN"),
    ("refcheck-kde.py", "كثافة النواة — scipy.stats.multivariate_normal"),
]
bad = 0
for script, what in SUITE:
    r = subprocess.run([sys.executable, os.path.join(HERE, script)], capture_output=True, text=True)
    verdict = "PASS" if r.returncode == 0 else "FAIL"
    if r.returncode != 0: bad += 1
    print("%-22s %-5s %s" % (script, verdict, what))
    if r.returncode != 0:
        print("   " + (r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[:200]))
print("=== %d من %d نجحت ===" % (len(SUITE) - bad, len(SUITE)))
sys.exit(0 if bad == 0 else 2)
