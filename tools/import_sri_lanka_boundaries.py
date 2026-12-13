"""Convert geoBoundaries ADM1 and Natural Earth land shapes into game masks."""
import json, sys, os
from shapely.geometry import shape
from shapely import points, covers
from PIL import Image, ImageDraw
import numpy as np

SOURCE=sys.argv[1]
COAST_SOURCE=sys.argv[2]
OUT=sys.argv[3]
WIDTH,HEIGHT=960,1600
MAP_WIDTH,MAP_HEIGHT=1024,1536
mapping={"Northern Province":"uthura","North Western Province":"wayamba","North Central Province":"uthuru_mada","Eastern Province":"nagenahira","Central Province":"madhyama","Western Province":"basnahira","Sabaragamuwa Province":"sabaragamuwa","Uva Province":"uva","Southern Province":"dakuna"}
doc=json.load(open(SOURCE,encoding="utf-8")); by_name={f['properties']['shapeName']:f['geometry'] for f in doc['features']}
if set(by_name)!=set(mapping): raise SystemExit("Expected all 9 named Sri Lanka provinces")
mask_img=Image.new('L',(WIDTH,HEIGHT),0); draw=ImageDraw.Draw(mask_img)
lon_center=(79.64+81.89)*.5; lat_center=(5.91+9.84)*.5
def project_ring(ring):
 return [((lon-lon_center)*920.0+1200.0)/2400.0*(WIDTH-1) for lon,lat,*_ in ring], [((lat_center-lat)*920.0+2000.0)/4000.0*(HEIGHT-1) for lon,lat,*_ in ring]
for name,geom in by_name.items():
 polygons=geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']]
 province_id=list(mapping).index(name)+1
 for polygon in polygons:
  for ring_index,ring in enumerate(polygon):
   px,py=project_ring(ring); coords=list(zip(px,py))
   draw.polygon(coords,fill=province_id if ring_index==0 else 0)
mask=np.asarray(mask_img,dtype=np.uint8)
mask_img.save(OUT)
print('Rendered province boundary mask',WIDTH,'x',HEIGHT,'coverage',int(np.count_nonzero(mask)))
base=os.path.dirname(OUT)
world_w,world_h=2400.0,4000.0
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
