"""Convert geoBoundaries ADM1 and Natural Earth land shapes into game masks."""
import json, sys, os
from shapely.geometry import shape, Point
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely import points, covers
from PIL import Image
import numpy as np

SOURCE=sys.argv[1]
COAST_SOURCE=sys.argv[2]
OUT=sys.argv[3]
WIDTH,HEIGHT=480,800
MAP_WIDTH,MAP_HEIGHT=1024,1536
mapping={"Northern Province":"uthura","North Western Province":"wayamba","North Central Province":"uthuru_mada","Eastern Province":"nagenahira","Central Province":"madhyama","Western Province":"basnahira","Sabaragamuwa Province":"sabaragamuwa","Uva Province":"uva","Southern Province":"dakuna"}
doc=json.load(open(SOURCE,encoding="utf-8")); by_name={f['properties']['shapeName']:shape(f['geometry']) for f in doc['features']}
if set(by_name)!=set(mapping): raise SystemExit("Expected all 9 named Sri Lanka provinces")
country=unary_union(list(by_name.values()))
xs=np.linspace(79.64,81.89,WIDTH); ys=np.linspace(9.84,5.91,HEIGHT)
mask=np.zeros((HEIGHT,WIDTH),dtype=np.uint8)
prepared={name:prep(geom) for name,geom in by_name.items()}
for iy,lat in enumerate(ys):
 for ix,lon in enumerate(xs):
  for name,poly in prepared.items():
   if poly.covers(Point(float(lon),float(lat))):
    mask[iy,ix]=list(mapping).index(name)+1; break
Image.fromarray(mask,mode='L').save(OUT)
print('Rendered province boundary mask',WIDTH,'x',HEIGHT,'coverage',int(np.count_nonzero(mask)))
base=os.path.dirname(OUT)
lon0,lat0=79.64,5.91
lon1,lat1=81.89,9.84
world_w,world_h=2400.0,4000.0
lon_center=(lon0+lon1)*.5; lat_center=(lat0+lat1)*.5
xs=np.linspace(-world_w*.5,world_w*.5,MAP_WIDTH)
zs=np.linspace(-world_h*.5,world_h*.5,MAP_HEIGHT)
gx,gz=np.meshgrid(xs,zs)
natural=json.load(open(COAST_SOURCE,encoding='utf-8'))
features=[f for f in natural['features'] if f.get('properties',{}).get('ADMIN')=='Sri Lanka']
if not features: raise SystemExit('Sri Lanka land polygon missing in Natural Earth source')
land=shape(features[0]['geometry'])
lons=lon_center+gx/920.0
lats=lat_center-gz/920.0
coast=np.asarray(covers(land,points(lons,lats)),dtype=np.uint8).reshape(MAP_HEIGHT,MAP_WIDTH)*255
Image.fromarray(coast,mode='L').save(os.path.join(base,'srilanka_coastline.png'))
print('Rendered province-union coastline',MAP_WIDTH,'x',MAP_HEIGHT)
