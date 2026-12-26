"""Build styles/bright-ar.json: OpenFreeMap «bright» with Arabic-first labels.

Every text layer that labels a feature by name prefers name:ar, then name.
Layers that print something else (road shields, house numbers, refs) are left
exactly as they are. The tile keys were measured, not assumed: at z14 over
Maadi, name:ar is on place 5/5, transportation_name 679/684, poi 198/484,
waterway 1/1, aerodrome 1/1. Glyphs: the style's three fontstacks all serve
the Arabic range 1536-1791 from tiles.openfreemap.org/fonts.
"""
import json, urllib.request, os, sys

SRC = "https://tiles.openfreemap.org/styles/bright"
BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "styles")
OUT_AR = os.path.join(BASE, "bright-ar.json")
OUT_EN = os.path.join(BASE, "bright-en.json")

def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "midex-mkstyle/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

style = json.loads(get(SRC))
patched, kept = [], []
for layer in style.get("layers", []):
    layout = layer.get("layout") or {}
    if "text-field" not in layout:
        continue
    field = json.dumps(layout["text-field"])
    if '"name' in field:
        layout["text-field"] = ["coalesce", ["get", "name:ar"], ["get", "name"]]
        patched.append(layer["id"])
    else:
        kept.append(layer["id"])
style.setdefault("metadata", {})
style["metadata"]["midex"] = "arabic-first labels; text-field = name:ar then name"
style["metadata"]["midex_source"] = SRC
os.makedirs(BASE, exist_ok=True)
with open(OUT_AR, "w", encoding="utf-8") as f:
    json.dump(style, f, ensure_ascii=False, separators=(",", ":"))
print("patched", len(patched), "layers:", ", ".join(patched))
print("left alone", len(kept), ":", ", ".join(kept))
print("bytes", os.path.getsize(OUT_AR))
# النسخة الإنجليزية: نفس النمط بلا تعديل، مستضافة معنا أيضًا حتى يتبع الأساسُ لغةَ الورقة
en = json.loads(get(SRC))
en.setdefault("metadata", {})
en["metadata"]["midex"] = "original bright labels (name_en then name); self-hosted for English sheets"
en["metadata"]["midex_source"] = SRC
with open(OUT_EN, "w", encoding="utf-8") as f:
    json.dump(en, f, ensure_ascii=False, separators=(",", ":"))
print("en bytes", os.path.getsize(OUT_EN))
