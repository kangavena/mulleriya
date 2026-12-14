"""Check main corridor connectivity, relief and settlement road clearance."""
import json, struct
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
D=Path(__file__).resolve().parents[1]/'godot_client/assets/data'
w=json.loads((D/'srilanka_world.json').read_text());osm=json.loads((D/'srilanka_osm_roads.json').read_text());routes=w['roads'][:-len(osm)]
# Main corridors must share junctions, rather than only appearing close on a map.
nodes=[{(p['x'],p['z']) for p in r} for r in routes];seen={0}
while True:
    found={i for i,n in enumerate(nodes) if any(n & nodes[j] for j in seen)}
    if found<=seen:break
    seen|=found
assert len(seen)==len(routes),f'Disconnected main routes: {set(range(len(routes)))-seen}'
b=(D/'srilanka_heightmap.bin').read_bytes();nx,nz,ww,wh=struct.unpack('<IIff',b[:16]);h=np.frombuffer(b[16:],dtype='<f4').reshape(nz,nx)
assert np.isfinite(h).all() and h.max()<120,'Invalid or excessive elevation'
samples=[]
for route in w['roads']:
    for a,b in zip(route,route[1:]):
        a=np.array([a['x'],a['z']]);b=np.array([b['x'],b['z']]);samples.extend(a+(b-a)*t for t in np.linspace(0,1,max(2,int(np.linalg.norm(b-a))+1)))
tree=cKDTree(samples);buildings=json.loads((D/'srilanka_buildings.json').read_text())['buildings'];dist=tree.query(np.array([r[:2] for r in buildings]))[0]
assert dist.min()>=5.9,f'Building center too close to road: {dist.min()}'
print(f'Connected main corridors: {len(routes)}; peak height: {h.max():.1f} m; buildings: {len(buildings)}; minimum road-center clearance: {dist.min():.2f} m')
