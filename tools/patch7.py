import io, sys

p = '/workspace/midex/js/ui.js'
s = io.open(p, encoding='utf-8').read()

old = '''      } else if (f.geometry.type === "Point") {
        const size = layer === "anchor" ? 22 : 26;
        const ic = L.divIcon({ className: "mx-sym", html: MX.sym.svg(cls(f), size), iconSize: [size, size], iconAnchor: [size / 2, size / 2] });
        L.marker([f.geometry.coordinates[1], f.geometry.coordinates[0]], { icon: ic, title: (f.properties && f.properties.label) || "" }).addTo(map);
      }
    }
  }'''

new = '''      } else if (f.geometry.type === "Point") {
        pts.push(f);
      }
    }

    /* الرموز على الهاتف تتكوّم فوق بعضها فتتحوّل بقعة. نجمعها في فقاعة بعددها
       عند التكبير المنخفض، وتنفصل عند التكبير — والعدد على الفقاعة هو عدد المعالم
       التي تمثّلها فعلًا، لا تقدير. */
    const pointLayer = L.layerGroup().addTo(map);
    function drawPoints() {
      pointLayer.clearLayers();
      const grid = 34;
      const buckets = new Map();
      for (const f of pts) {
        const ll = [f.geometry.coordinates[1], f.geometry.coordinates[0]];
        const q = map.latLngToContainerPoint(ll);
        const key = Math.floor(q.x / grid) + ":" + Math.floor(q.y / grid);
        if (!buckets.has(key)) buckets.set(key, []);
        buckets.get(key).push({ f, q, ll });
      }
      for (const arr of buckets.values()) {
        if (arr.length === 1) {
          const f = arr[0].f;
          const size = (f.properties && f.properties.layer) === "anchor" ? 22 : 26;
          const ic = L.divIcon({ className: "mx-sym", html: MX.sym.svg(cls(f), size), iconSize: [size, size], iconAnchor: [size / 2, size / 2] });
          L.marker(arr[0].ll, { icon: ic, title: (f.properties && f.properties.label) || "" }).addTo(pointLayer);
        } else {
          const cx = arr.reduce((a, b) => a + b.q.x, 0) / arr.length;
          const cy = arr.reduce((a, b) => a + b.q.y, 0) / arr.length;
          const ll = map.containerPointToLatLng([cx, cy]);
          const n = arr.length;
          const ic = L.divIcon({ className: "mx-sym", html: '<div class="mx-cluster">' + n + "</div>", iconSize: [30, 30], iconAnchor: [15, 15] });
          L.marker(ll, { icon: ic, title: n + " " + (ar ? spec.subject.arP : spec.subject.enP) })
            .on("click", () => map.setZoom(Math.min(map.getZoom() + 2, 18)))
            .addTo(pointLayer);
        }
      }
    }
    drawPoints();
    map.off("zoomend", map._mxPoints || function () {});
    map._mxPoints = drawPoints;
    map.on("zoomend", drawPoints);
  }'''
if old not in s:
    sys.exit('point anchor missing')
s = s.replace(old, new)

old2 = '''    const feats = (res.geo && res.geo.features) || [];
    const cls = (f) => (f.properties && f.properties.cls) ||'''
new2 = '''    const feats = (res.geo && res.geo.features) || [];
    const pts = [];
    const cls = (f) => (f.properties && f.properties.cls) ||'''
if old2 not in s:
    sys.exit('feats anchor missing')
s = s.replace(old2, new2)

io.open(p, 'w', encoding='utf-8').write(s)
print('clustering added to ui.js')

# css
p2 = '/workspace/midex/app.css'
c = io.open(p2, encoding='utf-8').read()
if '.mx-cluster' not in c:
    c += '''
/* فقاعة تجميع الرموز على الخريطة: العدد داخلها هو عدد المعالم التي تمثّلها */
.mx-cluster{width:30px;height:30px;border-radius:50%;background:#5B3E8E;color:#fff;
  display:flex;align-items:center;justify-content:center;font:600 12px "Segoe UI",Tahoma,sans-serif;
  border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.35)}
'''
    io.open(p2, 'w', encoding='utf-8').write(c)
    print('css added')
