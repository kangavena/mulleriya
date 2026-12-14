"""Filter imported settlement cells for road clearance and playable spacing."""
import json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
root=Path(__file__).resolve().parents[1]/'godot_client/assets/data'
world=json.loads((root/'srilanka_world.json').read_text())
path=Path(sys.argv[1]) if len(sys.argv)>1 else root/'srilanka_buildings.json'
data=json.loads(path.read_text())
points=[]
for route in world['roads']:
    for a,b in zip(route,route[1:]):
        a=np.array([a['x'],a['z']]);b=np.array([b['x'],b['z']])
        points.extend(a+(b-a)*t for t in np.linspace(0,1,max(2,int(np.linalg.norm(b-a))+1)))
roads=cKDTree(points)
kept=[];cells={}
for row in sorted(data['buildings'],key=lambda r:(-r[4],-r[2],r[0],r[1])):
    x,z=row[:2]
    if roads.query([x,z])[0]<6: continue
    if any(math.hypot(x-l['x'],z-l['z'])<max(25,l['pad_r']*.45) for l in world['landmarks']):continue
    cell=(math.floor(x/16),math.floor(z/16))
    if any(math.hypot(x-a,z-b)<16 for i in range(cell[0]-1,cell[0]+2) for j in range(cell[1]-1,cell[1]+2) for a,b in cells.get((i,j),[])):continue
    kept.append(row);cells.setdefault(cell,[]).append((x,z))
data['buildings']=kept
data['playable_filter']={'minimum_spacing_m':16,'road_clearance_m':6}
(root/'srilanka_buildings.json').write_text(json.dumps(data,separators=(',',':')))
print('Playable settlements',len(kept))
