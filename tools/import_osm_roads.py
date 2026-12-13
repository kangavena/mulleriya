"""Import routable Sri Lankan OSM roads into the game's local GPS projection."""
import json, math, osmium, sys
from PIL import Image, ImageDraw

# Road geometries derive from © OpenStreetMap contributors, ODbL 1.0.

PBF = sys.argv[1]
OUT = sys.argv[2]
LON_CENTER = (79.64 + 81.89) * 0.5
LAT_CENTER = (5.91 + 9.84) * 0.5
SCALE = 920.0
INCLUDE = {
    "motorway", "trunk", "primary", "secondary", "tertiary", "residential",
    "unclassified", "living_street", "road", "service", "track", "footway",
    "path", "cycleway", "steps", "bridleway", "pedestrian",
}
RASTER_WIDTH = {
    "motorway": 5, "trunk": 4, "primary": 3, "secondary": 3,
    "tertiary": 2, "residential": 1, "unclassified": 1,
    "living_street": 1, "road": 1, "service": 1, "track": 1,
    "footway": 1, "path": 1, "cycleway": 1, "steps": 1,
    "bridleway": 1, "pedestrian": 1,
}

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
            self.items.append({
                "type":highway,
                "name":w.tags.get("name", ""),
                "bridge":w.tags.get("bridge", "no") not in {"no", ""},
                "bridge_type":w.tags.get("bridge", ""),
                "tunnel":w.tags.get("tunnel", "no") not in {"no", ""},
                "layer":int(w.tags.get("layer", "0")) if w.tags.get("layer", "0").lstrip("-").isdigit() else 0,
                "surface":w.tags.get("surface", ""),
                "points":[{"x":p[0],"z":p[1]} for p in points],
            })

handler=Roads()
handler.apply_file(PBF, locations=True, idx="flex_mem")
with open(OUT,"w") as f: json.dump(handler.items,f,separators=(",",":"))
width,height=1024,1536
mask=Image.new("L",(width,height),0); draw=ImageDraw.Draw(mask)
for way in handler.items:
 coords=[(int((p["x"]+1200)/2400*(width-1)),int((p["z"]+2000)/4000*(height-1))) for p in way["points"]]
 if len(coords)>1: draw.line(coords,fill=255,width=RASTER_WIDTH[way["type"]])
mask.save(OUT.replace('.json','_mask.png'))
print("OSM roads exported",len(handler.items),"to",OUT,"and mask",mask.size,
      "bridges",sum(route["bridge"] for route in handler.items),
      "tunnels",sum(route["tunnel"] for route in handler.items))
