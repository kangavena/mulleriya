"""Reference-guided North Western Province landmarks."""
import bpy, math, os
OUT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','godot_client','assets','models'))
def M(n,c,r=.82,metal=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=metal;return m
ROCK=M('Athugala exposed granite',(.42,.40,.34)); STONE=M('Kurunegala memorial stone',(.57,.53,.44)); WHITE=M('Athugala seated Buddha white plaster',(.88,.85,.77)); GOLD=M('Memorial lettering brass',(.67,.48,.19),.35,.35); DARK=M('Clock dial shadow',(.11,.12,.11),.5); FACE=M('Clock face cream',(.94,.88,.71),.5); SAND=M('Kalpitiya coastal sand',(.66,.57,.37)); SEA=M('Puttalam lagoon water',(.08,.27,.34),.2); STEEL=M('Wind turbine pale steel',(.72,.76,.73),.52,.38); PALM=M('Dry coastal vegetation',(.14,.28,.11)); ROOF=M('Temple terracotta',(.42,.15,.08));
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
 bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=l);o=bpy.context.object;o.name=n;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);bpy.ops.object.shade_smooth();return o
def export(n):
 os.makedirs(OUT,exist_ok=True);bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,n+'.glb'),export_format='GLB',use_selection=True,export_apply=True,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_cameras=False,export_lights=False)
def athugala():
 clear();cube('Athugala rock base',(0,0,.2),(75,64,.4),ROCK,.3)
 # Low broad elephant-backed granite dome with raised head and sloping trunk.
 body=sphere('Ethagala crouching elephant body',(0,0,12),(30,22,12),ROCK)
 hump=sphere('Elephant rock back',(0,1,18),(22,18,11),ROCK)
 head=sphere('Elephant rock brow',(20,-3,14),(12,13,13),ROCK)
 trunk=sphere('Elephant rock trunk',(27,-4,7),(5.5,5.5,12),ROCK);trunk.rotation_euler.y=-.23
 for x in (-19,-8,8,18): sphere('Elephant rock haunch',(x,10,5),(8,9,5),ROCK)
 # Summit temple and 27 m seated Buddha statue, scaled to fit the mountaintop.
 cube('Athugala Viharaya terrace',(1,0,28),(29,24,1.4),STONE,.15)
 cube('Athugala image house',(1,4,32),(18,12,7),WHITE,.1);cube('Image house tiled roof',(1,4,36),(21,15,.8),ROOF,.08)
 cyl('Buddha lotus throne',(0,-3,29.3),7.4,1.4,STONE,32)
 sphere('Seated Buddha crossed legs',(0,-3,31.8),(6.8,4.2,2.1),WHITE)
 sphere('Seated Buddha robe torso',(0,-3,35.6),(4.5,3.8,4.6),WHITE)
 sphere('Buddha shoulder robe',(0,-3,38.2),(5.2,3.6,2.0),WHITE)
 sphere('Buddha head',(0,-3,41.2),(2.0,2.0,2.3),WHITE)
 sphere('Buddha ushnisha',(0,-3,43.2),(.8,.8,1.0),WHITE)
 for side in (-1,1):
  sphere('Buddha folded arm',(side*3.1,-3,34.2),(1.4,1.7,3.3),WHITE)
  for z in (38,39): sphere('Buddha hair curls',(side*.7,-4.55,z),(.22,.15,.22),STONE)
 # Summit flag poles and stone stairway winding up the slope.
 for x in (-12,14): cyl('Summit flag mast',(x,0,34),.12,12,STONE,12)
 for i in range(12):
  y=-28+i*3.2; z=1.5+i*2.0; x=-22+i*1.6;cube('Athugala pilgrim stair',(x,y,z),(7,3,.5),STONE,.08)
 export('athugala_elephant_rock')
def kurunegala_clock():
 clear();cube('Kurunegala war memorial plaza',(0,0,.25),(38,34,.5),STONE,.18)
 cube('Memorial foundation',(0,0,1.2),(10,10,1.6),STONE,.15)
 # Interwar memorial tower with buttressed square shaft and four readable faces.
 cube('Clock tower lower plinth',(0,0,3.0),(8.2,8.2,2.0),STONE,.12)
 cube('War memorial shaft',(0,0,9.0),(6.0,6.0,11.0),STONE,.1)
 for z in (4.4,13.8): cube('Tower cornice',(0,0,z),(7.2,7.2,.45),GOLD,.05)
 for side in (-1,1):
  # inset dial, outer border, cardinal markers and hands on north/south faces
  cyl('Clock face',(0,side*3.09,10.2),1.7,.16,FACE,48)
  cyl('Clock dial rim',(0,side*3.2,10.2),1.88,.18,GOLD,48)
  for i in range(12):
   a=math.tau*i/12;sphere('Clock dial hour stud',(math.sin(a)*1.42,side*3.32,10.2+math.cos(a)*1.42),(.10,.08,.10),DARK)
  cube('Clock minute hand',(0,side*3.35,10.56),(.11,.08,.95),DARK)
  hand=cube('Clock hour hand',(.35,side*3.36,10.05),(.73,.08,.12),DARK);hand.rotation_euler.y=side*.16
  sphere('Clock hand hub',(0,side*3.39,10.2),(.16,.08,.16),GOLD)
 # Square lantern stage with louvered openings under a pyramidal cap.
 cube('Clock tower belfry',(0,0,15.7),(7.2,7.2,3.1),STONE,.1)
 for side in (-1,1):
  cube('Belfry louver opening',(0,side*3.67,15.7),(2.6,.12,1.7),DARK)
  for z in (15.0,15.4,15.8,16.2,16.6): cube('Louver blade',(0,side*3.75,z),(2.5,.1,.09),GOLD)
 cube('Clock tower roof eave',(0,0,17.4),(9,9,.5),GOLD,.08)
 bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=5.5,radius2=.25,depth=4,location=(0,0,19.5),rotation=(0,0,math.pi/4));bpy.context.object.name='Clock tower pyramidal cap';bpy.context.object.data.materials.append(STONE)
 cyl('Tower brass finial',(0,0,22.0),.16,1.2,GOLD,12,.02)
 for x in (-13,13):
  cube('War remembrance inscription tablet',(x,0,2.3),(2.8,.35,2.4),STONE,.08)
  for z in (2.2,2.5,2.8): cube('Memorial inscription line',(x,-.21,z),(1.5,.06,.05),GOLD)
 export('kurunegala_war_memorial_tower')
def windfarm():
 clear();cube('Kalpitiya wind farm coastal plain',(0,0,.12),(110,86,.24),SAND,.1);cube('Puttalam lagoon',(0,39,.2),(120,25,.2),SEA)
 for row in range(2):
  for col in range(4):
   x=-39+col*26;y=-25+row*34
   cyl('Kalpitiya tapered turbine mast',(x,y,16),1.15,31,STEEL,16,.48)
   hubz=32; sphere('Wind turbine hub',(x,y,hubz),(.85,.85,.85),STEEL)
   # Three long tapered blades in a pinwheel plane facing the lagoon.
   for angle in (0,2*math.pi/3,4*math.pi/3):
    length=14; a=angle+math.pi/2
    blade=cube('Three blade rotor',(x+math.cos(a)*length/2,y-.5,hubz+math.sin(a)*length/2),(1.0,1.1,length),STEEL,.18)
    blade.rotation_euler.y=-a
   cube('Turbine access road',(x,y-8,.4),(3.5,20,.25),STONE)
 for i in range(12):
  x=-52+i*9.5;sphere('Coastal scrub mound',(x,-36+(i%2)*6,1),(3.0,2.4,1.0),PALM)
 export('kalpitiya_wind_farm')
if __name__=='__main__':athugala();kurunegala_clock();windfarm()
