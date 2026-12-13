"""Sample public SRTM 1 arc-second tiles into the game's 241x401 terrain grid."""
import gzip, os, urllib.request
import numpy as np

OUT=os.path.join(os.path.dirname(__file__),'..','godot_client','assets','data')
CACHE='/tmp/mulleriya-srtm'
os.makedirs(CACHE,exist_ok=True)
NX,NZ=481,801
WORLD_W,WORLD_H=2400.0,4000.0
LAT_MIN,LAT_MAX=5.91,9.84
LON_MIN,LON_MAX=79.64,81.89
LAT_CENTER=(LAT_MIN+LAT_MAX)*.5
LON_CENTER=(LON_MIN+LON_MAX)*.5
SCALE=920.0
xs=np.linspace(-WORLD_W*.5,WORLD_W*.5,NX)
zs=np.linspace(-WORLD_H*.5,WORLD_H*.5,NZ)
gx,gz=np.meshgrid(xs,zs)
lons=LON_CENTER+gx/SCALE
lats=LAT_CENTER-gz/SCALE
result=np.full((NZ,NX),np.nan,dtype=np.float32)
for south in range(5,10):
 for west in range(79,82):
  mask=(np.floor(lats)==south)&(np.floor(lons)==west)
  if not mask.any(): continue
  name=f'N{south:02d}E{west:03d}.hgt.gz'
  path=os.path.join(CACHE,name)
  if not os.path.exists(path):
   url=f'https://elevation-tiles-prod.s3.amazonaws.com/skadi/N{south:02d}/{name}'
   try: urllib.request.urlretrieve(url,path)
   except Exception as e: print('skip missing SRTM tile',name,e); continue
  try: tile=np.frombuffer(gzip.open(path,'rb').read(),dtype='>i2').reshape(3601,3601)
  except Exception as e: print('skip invalid SRTM tile',name,e); continue
  rows=np.clip(np.rint((south+1-lats[mask])*3600).astype(int),0,3600)
  cols=np.clip(np.rint((lons[mask]-west)*3600).astype(int),0,3600)
  vals=tile[rows,cols].astype(np.float32)
  vals[vals <= 0]=np.nan
  result[mask]=vals
  print(name,'samples',int(np.count_nonzero(np.isfinite(vals))))
valid=np.isfinite(result)
if valid.sum()<NX*NZ*.35: raise SystemExit(f'SRTM coverage too low: {valid.mean():.1%}')
# Fill small voids and sea samples from nearest valid elevation. The terrain generator
# applies its coastline/land mask, so ocean cells are not used as terrain elevations.
from scipy.ndimage import distance_transform_edt
_,nearest=distance_transform_edt(~valid,return_indices=True)
result[~valid]=result[nearest[0][~valid],nearest[1][~valid]]
path=os.path.join(OUT,'srilanka_srtm_heightmap.bin')
result.astype('<f4').tofile(path)
print('wrote',path,'coverage',round(float(valid.mean()),3),'height range',float(result.min()),float(result.max()))
