"""Reference-guided Sabaragamuwa Province landmarks."""
import bpy, math, os
OUT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','godot_client','assets','models'))
def M(n,c,r=.82,metal=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=metal;return m
STONE=M('Ratnapura river stone',(.48,.43,.35)); PLASTER=M('Clock tower lime plaster',(.80,.77,.67)); ROOF=M('Ratnapura clay tile',(.44,.16,.09)); BRASS=M('Clock dial brass',(.69,.49,.18),.34,.4); FACE=M('Clock face ivory',(.93,.88,.72),.5); DARK=M('Gem mine pit shadow',(.08,.07,.05)); TIMBER=M('Gem mine timber props',(.30,.18,.09)); SOIL=M('Ratnapura wet red earth',(.34,.20,.12)); WATER=M('Gem wash water',(.09,.30,.34),.22); RAINFOREST=M('Sinharaja rainforest foliage',(.06,.23,.09)); LEAF=M('Rainforest canopy leaves',(.09,.31,.11)); PATH=M('Forest trail timber',(.39,.30,.19)); SIGN=M('Forest entrance signboard',(.27,.16,.08));
def clear():bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def cube(n,l,s,m,bev=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=l);o=bpy.context.object;o.name=n;o.dimensions=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 if bev:q=o.modifiers.new('Weathered edges','BEVEL');q.width=bev;q.segments=2;o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
 return o
def cyl(n,l,r,d,m,v=24,r2=None):
 if r2 is None:bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d,location=l)
 else:bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r2,depth=d,location=l)
 o=bpy.context.object;o.name=n;o.data.materials.append(m);return o
def sphere(n,l,s,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=l);o=bpy.context.object;o.name=n;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);bpy.ops.object.shade_smooth();return o
def export(n):
 os.makedirs(OUT,exist_ok=True);bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,n+'.glb'),export_format='GLB',use_selection=True,export_apply=True,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_cameras=False,export_lights=False)
def clock():
 clear();cube('Ratnapura town clock square',(0,0,.25),(38,34,.5),STONE,.15);cube('Memorial tower plinth',(0,0,1.3),(10,10,2.1),STONE,.15)
 cube('Clock tower lower shaft',(0,0,7.2),(7,7,10),PLASTER,.12)
 for z in (3.0,12.0):cube('Tower string cornice',(0,0,z),(8,8,.45),BRASS,.06)
 cube('Upper clock belfry',(0,0,14.4),(8.2,8.2,4.0),PLASTER,.12)
 for side in (-1,1):
  cyl('Four sided clock dial',(0,side*4.18,7.5),1.75,.15,FACE,48);cyl('Clock face brass rim',(0,side*4.29,7.5),1.95,.16,BRASS,48)
  for i in range(12):
   a=math.tau*i/12;sphere('Clock hour pin',(math.sin(a)*1.48,side*4.4,7.5+math.cos(a)*1.48),(.09,.07,.09),DARK)
  cube('Clock minute hand',(0,side*4.43,7.88),(.1,.08,.92),DARK)
  h=cube('Clock hour hand',(.32,side*4.44,7.45),(.7,.08,.13),DARK);h.rotation_euler.y=side*.15
  sphere('Clock hand pin',(0,side*4.46,7.5),(.16,.07,.16),BRASS)
  cube('Belfry louver opening',(0,side*4.18,14.5),(2.6,.12,2.1),DARK)
  for z in (13.7,14.1,14.5,14.9,15.3):cube('Belfry louver',(0,side*4.28,z),(2.4,.08,.1),PLASTER)
 cube('Tower roof eaves',(0,0,16.6),(9.5,9.5,.45),BRASS,.08)
 bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=5.5,radius2=.35,depth=4,location=(0,0,18.7),rotation=(0,0,math.pi/4));bpy.context.object.name='Clock tower pyramidal roof';bpy.context.object.data.materials.append(ROOF)
 cyl('Clock tower finial',(0,0,21.2),.18,1.4,BRASS,12,.02)
 for x in (-14,14):
  for y in (-10,10):cyl('Town square lamp post',(x,y,2.1),.1,3.8,STONE,12);sphere('Town square lamp globe',(x,y,4.2),(.28,.28,.28),FACE)
 export('ratnapura_memorial_clock')
def gemmine():
 clear();cube('Gem field laterite soil',(0,0,.1),(62,54,.2),SOIL,.1)
 # Traditional small shaft pits with timbered collars, ladders and manually supported frames.
 for idx,(x,y,depth) in enumerate(((-17,-9,10),(0,-11,13),(17,-8,9),(-10,12,12),(10,13,11))):
  cyl('Gem pit collar',(x,y,.6),5.0,.6,STONE,24)
  cyl('Open gem shaft',(x,y,-depth/2),3.7,depth,DARK,24)
  for dx in (-3.4,3.4):
   cube('Pit timber brace post',(x+dx,y,3.0),(.35,.35,5.4),TIMBER)
   cube('Pit timber crossbeam',(x+dx,y,5.7),(1.2,.35,.3),TIMBER)
  cube('Gem shaft pulley beam',(x,y,6.1),(8,.32,.32),TIMBER)
  cyl('Hand winch drum',(x+4.4,y,5.3),.28,1.1,STONE,12);cyl('Pulley wheel',(x+4.5,y,6.4),.75,.2,TIMBER,20)
  cube('Gem pit ladder',(x-1.6,y-.5,-depth*.35),(.22,.2,depth*.65),TIMBER)
  for z in range(-int(depth*.6),2,2):cube('Ladder rung',(x-1.6,y-.65,z),(.22,1.1,.14),TIMBER)
 # Illam gravel wash troughs and simple drainage channel.
 for x in (-21,-7,7,21):cube('Gem gravel washing sluice',(x,22,1.2),(10,4,.65),STONE,.08)
 cube('Wash-water channel',(0,27,.45),(54,2,.25),WATER)
 for i in range(12):
  x=-25+i*4.5;sphere('Gem bearing gravel pile',(x,18+(i%2)*2,1.2),(1.8,1.2,.7),STONE)
 for x in (-25,25):cube('Mine shade shelter post',(x,0,4),(.3,.3,7),TIMBER)
 cube('Mine workers shade awning',(0,0,7),(54,12,.35),ROOF)
 export('ratnapura_gem_mine')
def sinharaja():
 clear();cube('Kudawa rainforest entrance ground',(0,0,.1),(70,68,.2),SOIL,.1)
 # Dense multilayer canopy built from broad trunks, buttress roots, lianas and understory.
 for x in (-29,-20,-10,2,13,24,31):
  for y in (10,24,34):
   h=18+(abs(x+y)%9);cyl('Sinharaja emergent tree trunk',(x,y,h/2),.6+(abs(x)%3)*.14,h,TIMBER,12)
   for dx in (-1,1):cube('Rainforest buttress root',(x+dx*1.6,y,h*.12),(3.4,.38,h*.24),TIMBER)
   sphere('Dense rainforest crown',(x,y,h+.5),(6.0,5.5,5.0),RAINFOREST)
   for i in range(6):
    a=i*math.tau/6;sphere('Canopy leaf cluster',(x+math.cos(a)*4.5,y+math.sin(a)*4,h+1.0),(3.2,3.0,2.7),LEAF)
 # Forest Department style entry kiosk, timber gate and a raised trail boardwalk.
 cube('Kudawa ranger ticket kiosk',(0,-23,3.2),(12,8,6),SIGN,.12);cube('Ranger kiosk roof',(0,-23,6.5),(14,10,.5),ROOF,.08)
 cube('Sinharaja reserve name board',(0,-18.7,5.6),(8,.18,2.3),TIMBER)
 for z in (5.0,5.4,5.8,6.2):cube('Entrance sign lettering line',(0,-18.82,z),(5.4,.05,.06),FACE)
 for x in (-9,9):cube('Forest entrance gate post',(x,-11,4),(.7,.7,8),TIMBER);sphere('Gate post cap',(x,-11,8.2),(.7,.7,.5),ROOF)
 cube('Timber visitor access gate',(0,-11,3.1),(17,.35,.45),TIMBER)
 for i in range(10):
  y=-7+i*5;cube('Rainforest boardwalk plank',(0,y,1.2),(5,4.5,.35),PATH)
  for x in (-2.5,2.5):cube('Boardwalk hand rail',(x,y,2.2),(.14,4.5,.14),TIMBER)
 cube('Forest stream',(22,5,.25),(8,52,.2),WATER)
 for i in range(10):
  y=-20+i*5;sphere('Stream boulder',(17,y,.6),(2.1,2.0,.8),STONE if 'STONE' in globals() else TIMBER)
 export('sinharaja_kudawa_gate')
if __name__=='__main__':clock();gemmine();sinharaja()
