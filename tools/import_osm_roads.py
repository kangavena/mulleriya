"""Import routable Sri Lankan OSM roads into the game's local GPS projection."""
import json, math, osmium, sys

# Road geometries derive from © OpenStreetMap contributors, ODbL 1.0.

PBF = sys.argv[1]
OUT = sys.argv[2]
LON_CENTER = (79.64 + 81.89) * 0.5
LAT_CENTER = (5.91 + 9.84) * 0.5
SCALE = 920.0
INCLUDE = {"motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street"}

def project(lon, lat):
    return [round((lon-LON_CENTER)*SCALE, 1), round((LAT_CENTER-lat)*SCALE, 1)]

class Roads(osmium.SimpleHandler):
    def __init__(self):
        super().__init__(); self.items=[]; self.dropped=0
    def way(self, w):
        highway=w.tags.get("highway", "")
        if highway not in INCLUDE: return
        points=[]; last=None
        for node in w.nodes:
            if not node.location.valid(): continue
            lon,lat=node.lon,node.lat
            if not (79.62 <= lon <= 81.92 and 5.89 <= lat <= 9.86): continue
            if last is None or math.hypot((lon-last[0])*1000,(lat-last[1])*1000)>=11:
                points.append(project(lon,lat));last=(lon,lat)
        if len(points)>=2:
            self.items.append({"type":highway,"name":w.tags.get("name", ""),"points":[{"x":p[0],"z":p[1]} for p in points]})

handler=Roads()
handler.apply_file(PBF, locations=True, idx="flex_mem")
with open(OUT,"w") as f: json.dump(handler.items,f,separators=(",",":"))
print("OSM roads exported",len(handler.items),"to",OUT)
