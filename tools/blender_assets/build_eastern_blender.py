"""Reference-guided Eastern Province models: Fort Frederick, Trinco tanks,
Kallady/Lady Manning bridge, and Arugam Bay fishing/surf coast."""
import bpy, math, os
OUT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','godot_client','assets','models'))
def M(n,c,r=.82,metal=0):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=r; p.inputs['Metallic'].default_value=metal; return m
STONE=M('Trinco laterite and coral stone',(.48,.40,.29)); BRICK=M('Fort brickwork',(.50,.23,.14)); GRASS=M('Dry eastern grass',(.32,.33,.13)); SEA=M('Indian Ocean blue',(.025,.20,.31),.2,.1); LAGOON=M('Batticaloa lagoon water',(.08,.31,.36),.23); STEEL=M('Weathered bridge steel',(.18,.23,.24),.4,.62); TANK=M('Oil tank weathered steel',(.44,.49,.48),.52,.62); ROOF=M('Tank roof and corrugated iron',(.28,.33,.32),.58,.5); SAND=M('Arugam pale beach sand',(.74,.62,.40)); WHITE=M('Fishing boat painted wood',(.83,.79,.64)); TIMBER=M('Coastal timber',(.31,.18,.09)); PALM=M('Palmyra and coastal palm',(.11,.29,.12)); SURF=M('Foamy surf',(.71,.81,.76),.22); DARK=M('Fort shadow and openings',(.08,.07,.05)); PLASTER=M('Koneswaram temple plaster',(.86,.67,.34));
def clear(): bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def cube(n,l,s,m,bev=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=l); o=bpy.context.object; o.name=n; o.dimensions=s; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m)
 if bev:
  q=o.modifiers.new('Worn coastal edges','BEVEL'); q.width=bev; q.segments=2; o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
 return o
def cyl(n,l,r,d,m,v=20,r2=None):
 if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d,location=l)
 else: bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r2,depth=d,location=l)
 o=bpy.context.object; o.name=n; o.data.materials.append(m); return o
def sphere(n,l,s,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=l); o=bpy.context.object; o.name=n; o.scale=s; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def export(n):
 os.makedirs(OUT,exist_ok=True); bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,n+'.glb'),export_format='GLB',use_selection=True,export_apply=True,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_cameras=False,export_lights=False)
def fort():
 clear(); cube('Rocky Swami Rock promontory',(0,0,1),(82,64,2),STONE,.4)
 # Fort Frederick's triangular headland and Portuguese-era bastion plan.
 for a in (0,2*math.pi/3,4*math.pi/3):
  x=27*math.cos(a); y=20*math.sin(a); cyl('Angular fort bastion',(x,y,5.5),9,9,STONE,3)
  for side in (-1,1): cube('Bastion parapet',(x+side*2,y,9.1),(2,13,.7),BRICK,.12)
 # Curtain walls, firing walk and parapet crenels.
 for x in (-25,25):
  cube('Fort curtain wall',(x,0,5),(3,39,9),STONE,.25)
  cube('Rampart coping',(x,0,9.7),(3.8,40,.8),BRICK,.1)
  for y in range(-18,20,5): cube('Wall merlon',(x,y,10.5),(3.5,1.2,1.4),STONE,.08)
 for y in (-20,20): cube('Fort cross wall',(0,y,5),(48,3,9),STONE,.2)
 # Historic arched landward gate and sentry building.
 cube('Fort gateway mass',(0,-20,6),(15,5,12),BRICK,.15); cube('Gate passage',(0,-22.7,4.0),(5,.2,7.4),DARK)
 for x in (-5.8,5.8): cube('Gate pilaster',(x,-23,6),(1.2,.7,12),STONE,.1)
 cube('Gate lintel',(0,-23,10),(13,1.1,1.5),STONE,.1)
 for x in (-15,15):
  cube('Barrack building',(x,7,5),(12,14,8),PLASTER,.15); cube('Barrack tiled roof',(x,7,9.3),(14,16,1.0),BRICK,.1)
  for wx in (-4,0,4): cube('Barrack window',(x+wx,-.15,5),(1.5,.15,2.4),DARK)
 # Small Koneswaram shrine silhouette at the high seaward point.
 cube('Koneswaram shrine plinth',(0,25,2.1),(18,13,2.2),STONE,.12); cube('Koneswaram sanctum',(0,25,5.8),(12,9,6.0),PLASTER,.15)
 cyl('Temple vimana base',(0,25,10),5.2,2,PLASTER,8,3.8); cyl('Temple crown',(0,25,12.4),2.6,3,PLASTER,8,.35)
 # Coastal cliff drops and Indian Ocean are staged around the bastions.
 for x in range(-36,37,12): cube('Swami Rock cliff face',(x,31,-5),(14,10,12),STONE,.25)
 cube('Harbour bluewater',(0,49,-2),(110,50,.3),SEA)
 export('fort_frederick')
def tanks():
 clear(); cube('Upper tank farm red earth apron',(0,0,.2),(100,86,.4),GRASS)
 # The site is remembered for its 99-tank upper farm; game scale preserves a dense 9x11 arrangement.
 for row in range(9):
  for col in range(11):
   x=(col-5)*8.5; y=(row-4)*8.5; radius=2.7 if (row+col)%5 else 3.0; h=5.8+(row*col%3)*.35
   cyl('China Bay storage tank %02d'%(row*11+col+1),(x,y,h/2+.4),radius,h,TANK,24)
   cyl('Floating tank roof',(x,y,h+.42),radius*.97,.32,ROOF,24)
   cyl('Roof vent',(x+radius*.48,y,h+.9),.2,.7,STEEL,12)
   for z in (1.3,h-1.0): cyl('Tank reinforcement band',(x,y,z),radius*1.01,.14,STEEL,24)
 for y in (-39,39): cube('Tank farm pipeline',(0,y,1.3),(96,.5,.5),STEEL)
 for x in (-47,47): cube('Perimeter access lane',(x,0,.45),(1.5,82,.2),STONE)
 for x in (-30,0,30): cube('Pump house',(x,43,3),(12,7,5),STONE,.15); cube('Pump house roof',(x,43,5.7),(13,8,.5),ROOF)
 export('oil_tank_farm')
def bridge():
 clear(); cube('Batticaloa Lagoon water',(0,0,.05),(120,60,.2),LAGOON)
 # Old Lady Manning steel truss and newer adjacent road deck, compressed to 72 m.
 for yy,mat in ((-5,STEEL),(5,STONE)):
  cube('Kallady bridge road deck',(0,yy,8),(78,5,1),mat,.08)
  for x in range(-39,40,13): cyl('Lagoon bridge pier',(x,yy,4),1.25,8,STONE,16)
 # Lattice trusses along both outer faces of the historic narrow steel bridge.
 for side in (-1,1):
  y=-5+side*2.35
  cube('Lady Manning lower chord',(0,y,8.8),(79,.3,.35),STEEL)
  cube('Lady Manning upper chord',(0,y,14.2),(79,.3,.35),STEEL)
  for index in range(13):
   x=-39+index*6.5
   cube('Steel truss vertical',(x,y,11.5),(.32,.32,5.4),STEEL)
  for index in range(12):
   x=-36+index*6.5
   bar=cube('Steel truss diagonal',(x,y,11.5),(9,.28,.3),STEEL); bar.rotation_euler.y=math.radians(35 if x<0 else -35)
  for x in (-39,39): cube('Truss portal frame',(x,y,11.5),(.5,.4,6),STEEL)
 # Lamp posts, road railings and lanterns on the parallel newer deck.
 for x in range(-34,35,17):
  for y in (3,7):
   cyl('New bridge light pole',(x,y,10.2),.12,4.4,STEEL,12); sphere('Bridge light',(x,y,12.6),(.27,.27,.25),WHITE)
 # low island/mangrove tufts reinforce the shallow lagoon landscape
 for x in (-49,49):
  for y in (-18,18): sphere('Lagoon mangrove island',(x,y,.6),(9,6,1.3),GRASS)
 export('kallady_lady_manning_bridge')
def arugam():
 clear(); cube('Arugam Bay lagoon',(0,14,.1),(90,42,.2),LAGOON); cube('Indian Ocean surf',(0,-34,.05),(100,32,.2),SEA); cube('Arugam sand spit',(0,-10,.4),(100,22,.8),SAND,.3)
 for i in range(7):
  y=-28+i*2.7; cube('Long shore surf line',(0,y,.65),(94,.24,.18),SURF,.08)
 # Fishing catamarans and beach seine activity.
 for x,y,rot in ((-30,-6,.05),(-12,-13,-.08),(10,-7,.04),(29,-15,-.04)):
  hull=cube('Outrigger fishing boat hull',(x,y,1.0),(9,1.25,.65),WHITE,.15); hull.rotation_euler.z=rot
  for side in (-1,1):
   cube('Fishing outrigger float',(x,y+side*2.1,.85),(7,.34,.38),TIMBER,.1)
   cube('Outrigger crossbeam',(x,y+side*1.15,1.2),(.35,2.5,.22),TIMBER)
  cyl('Fishing mast',(x,y,3.3),.08,4.5,TIMBER,10)
  cube('Tied fishing net bundle',(x+2,y,1.5),(3,.8,.55),TIMBER)
 # Low beach-front surf huts and a board-rack / fishing-store row.
 for x in (-38,-24,24,39):
  cube('Arugam Bay beach hut',(x,-2,2.1),(8,6,3.5),WHITE,.12); cube('Palm thatch pitched roof',(x,-2,4.2),(9,7,.55),TIMBER,.1)
  for dx in (-2,2): cube('Hut shaded doorway',(x+dx,-5.05,1.8),(1.2,.12,2.2),DARK)
 # Palmyra-lined sand road, surfboard rack and low lagoon-side vegetation.
 cube('Arugam Bay coastal road',(0,4,1),(94,5,.3),STONE)
 for x in range(-42,44,12):
  cyl('Coastal palmyra trunk',(x,7,5),.3,9,TIMBER,12)
  for i in range(7):
   a=i*math.tau/7; fr=cube('Palmyra frond',(x+math.cos(a)*2,7+math.sin(a)*2,9),(4,.16,.12),PALM); fr.rotation_euler.z=a
 cube('Surfboard rack',(16,-3,1.5),(5,.8,2.3),TIMBER)
 for x in (14,15.2,16.4,17.6): cube('Surfboards',(x,-3,2.7),(.75,.16,2.4),WHITE)
 for x in (-42,42): sphere('Dune grass',(x,-21,1.2),(8,4,1.7),GRASS)
 export('arugam_bay_scene')
if __name__=='__main__': fort(); tanks(); bridge(); arugam()
