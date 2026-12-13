"""Reference-guided Northern Province landmarks."""
import bpy, math, os
OUT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','godot_client','assets','models'))
def M(n,c,r=.82,metal=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=metal;return m
CORAL=M('Jaffna coral limestone',(.68,.59,.42)); BRICK=M('Dutch fort brick',(.49,.24,.14)); STONE=M('Northern granite trim',(.47,.43,.35)); WHITE=M('Jaffna library plaster',(.88,.86,.78)); GOLD=M('Nallur temple gold',(.74,.50,.13),.34,.4); RED=M('Nallur vermilion detailing',(.56,.13,.08)); BLUE=M('Nallur indigo accents',(.10,.18,.38)); DARK=M('Door and window recess',(.09,.08,.07)); WATER=M('Jaffna lagoon water',(.06,.27,.34),.2); GRASS=M('Jaffna palmyrah garden',(.20,.29,.12)); TANK=M('Vavuniya tank water',(.08,.27,.34),.22); WOOD=M('Northern timber',(.27,.18,.10));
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
def star_fort(name='Jaffna',mannar=False):
 clear(); dims=38 if not mannar else 30; cube('Coastal fort island court',(0,0,.2),(dims*2,dims*1.7,.4),CORAL,.2); cube('Lagoon moat',(0,0,-.2),(dims*2+12,dims*1.7+12,.12),WATER)
 # Four angular Dutch bastions with curtain walls, ditch and central courtyard.
 for a in (math.pi/4,3*math.pi/4,5*math.pi/4,7*math.pi/4):
  x=math.cos(a)*dims*.72;y=math.sin(a)*dims*.62;cyl('Angular Dutch bastion',(x,y,4.2),8 if not mannar else 6.4,7.8,CORAL,4)
  for side in (-1,1):cube('Bastion parapet',(x+side*2,y,8.2),(2.0,12,.65),BRICK,.08)
 for x in (-dims*.62,dims*.62):cube('Fort curtain wall',(x,0,4.2),(2.6,dims*1.35,8.3),CORAL,.15)
 for y in (-dims*.62,dims*.62):cube('Fort curtain wall',(0,y,4.2),(dims*1.3,2.6,8.3),CORAL,.15)
 for x in (-dims*.62,dims*.62):
  for y in range(-int(dims*.5),int(dims*.5),7):cube('Rampart merlon',(x,y,9.0),(2.8,1.7,1.1),BRICK,.05)
 # Main landward gatehouse with arched passage and bridge over the moat.
 gy=-dims*.62;cube('Fort gatehouse',(0,gy,5.5),(13,4,11),BRICK,.12);cube('Gate tunnel',(0,gy-2.1,4.2),(4.5,.15,7.5),DARK)
 for x in (-5.2,5.2):cube('Gate limestone pier',(x,gy-2.3,5.5),(1.2,.7,11),CORAL,.1)
 cube('Gate lintel',(0,gy-2.4,10),(12,.9,1.2),CORAL,.08);cube('Fort drawbridge approach',(0,gy-9,1.0),(8,14,.5),WOOD,.1)
 # Dutch barrack/court house wing and chapel in the inner courtyard.
 for x,y in ((-12,0),(12,0),(0,12)):
  cube('Fort colonial barrack',(x,y,3.8),(10,13,7.2),CORAL,.1);cube('Barrack clay tile roof',(x,y,7.7),(12,15,.8),BRICK,.08)
  for wx in (-3,0,3):cube('Barrack window recess',(x+wx,y-6.6,4.2),(1.3,.15,2.4),DARK)
 if mannar:
  cube('Mannar chapel nave',(0,2,3.1),(8,14,5.5),WHITE,.1);cube('Chapel front door',(0,-5.2,2.6),(2,.15,3.5),DARK)
  for x in (-6,6):cube('Fort courthouse wing',(x,0,3),(5,10,5),CORAL,.08)
 else:
  cube('Jaffna fort church',(0,3,4),(12,17,8),WHITE,.1);cube('Church portico',(0,-6,5),(14,3,6),WHITE,.1)
  cyl('Church bell tower',(0,12,10),2,8,WHITE,12,.8);cyl('Bell tower cap',(0,12,14),2.3,1,BRICK,12,.2)
 export('mannar_star_fort' if mannar else 'jaffna_dutch_star_fort')
def gopuram():
 clear();cube('Nallur temple sacred court',(0,0,.4),(64,56,.8),CORAL,.1);cube('Inner temple plinth',(0,4,1.2),(32,30,1.0),GOLD,.1)
 cube('Kandaswamy main shrine',(0,5,6),(22,18,9),WHITE,.1);cube('Inner shrine roof',(0,5,11),(24,20,.8),GOLD,.1)
 # Five-tier eastern entrance gopuram, progressively narrowing Dravidian storeys.
 cube('Gopuram gate base',(0,-16,3),(18,6,6),GOLD,.1);cube('Gopuram passage',(0,-19.2,2.8),(4,.15,4.8),DARK)
 for level in range(6):
  w=16-level*2.0;z=6.4+level*3.0;h=2.7
  cube('Nallur gopuram storey %d'%level,(0,-16,z),(w,5.5,h),WHITE if level%2 else GOLD,.08)
  cube('Gopuram red lintel',(0,-18.8,z-h*.35),(w+1,.22,.35),RED,.04)
  for x in (-w*.32,0,w*.32):
   sphere('Gopuram sculpted deity',(x,-19.0,z),(0.52,.35,.9),RED if x else GOLD)
  for x in (-w*.43,w*.43):cyl('Gopuram corner finial',(x,-16,z+h*.5),.38,.8,GOLD,12,.12)
 cyl('Gopuram kalasam',(0,-16,25.5),.3,1.6,GOLD,12,.04)
 for x,y in ((-24,0),(24,0),(0,22)):
  cube('Nallur outer prakaram gateway',(x,y,5),(8,5,9),WHITE,.08);cube('Prakaram gateway opening',(x,y-2.6,3.2),(2.5,.15,5.2),DARK)
 # Low outer precinct walls and traditional oil-lamp line.
 for y in (-26,26):cube('Nallur prakaram wall',(0,y,2.2),(58,.65,3.2),WHITE,.08)
 for x in (-30,30):cube('Nallur prakaram wall',(x,0,2.2),(.65,50,3.2),WHITE,.08)
 for x in range(-20,21,10):cyl('Temple brass lamp pillar',(x,-22,2.2),.2,3.6,GOLD,12)
 export('nallur_kandaswamy_complex')
def library():
 clear();cube('Jaffna Public Library garden plinth',(0,0,.25),(58,42,.5),GRASS,.1)
 cube('Library central portico',(0,-13,6),(24,10,11),WHITE,.12);cube('Library central hall',(0,0,7),(28,20,13),WHITE,.12)
 for x in (-20,20):cube('Symmetric library wing',(x,1,5),(15,26,9),WHITE,.1)
 # Central hemispherical dome and small corner cupolas recall the Dravidian-classical design.
 cyl('Library dome drum',(0,0,14.4),7.2,2.5,WHITE,48);sphere('Jaffna Library central dome',(0,0,17.1),(7.2,7.2,4.8),WHITE)
 cyl('Dome crown lantern',(0,0,21.4),2.0,1.4,WHITE,24,1.4);cyl('Dome finial',(0,0,22.7),.22,1.4,GOLD if 'GOLD' in globals() else CORAL,12,.02)
 for x in (-20,20):
  for y in (-10,12):sphere('Wing corner cupola',(x,y,10),(2.2,2.2,2.8),WHITE)
 # Columned entrance and repeated arched windows.
 for x in range(-9,10,3):cyl('Library portico column',(x,-18,5.5),.42,8.2,WHITE,16)
 cube('Library portico entablature',(0,-18,10),(27,1.3,1.2),WHITE,.08)
 for x in (-20,-15,15,20):
  for y in (-12,0,12):cube('Library window recess',(x,y-13,5.3),(2.2,.14,4.2),CORAL)
 export('jaffna_public_library')
def elephant_pass():
 clear();cube('Elephant Pass northern lagoon',(0,0,.05),(116,70,.15),WATER);cube('Causeway sand spit',(0,0,.8),(116,16,1.6),CORAL,.4)
 for x in range(-55,56,11):cube('Causeway culvert pier',(x,0,1.2),(2,18,2.4),CORAL,.1)
 cube('A9 causeway road deck',(0,0,2.0),(118,9,.5),STONE,.1)
 for side in (-1,1):cube('Causeway safety parapet',(0,side*4.6,2.7),(118,.32,1.2),WHITE,.05)
 for x in range(-54,56,9):
  cube('Roadside lane marker',(x,0,2.35),(.25,8,.06),GOLD)
 # checkpoint gate, watch towers and low scrub islands
 for x in (-23,23):
  cube('Checkpoint guard post',(x,0,6),(7,7,8),CORAL,.1);cube('Guard slit',(x,-3.6,6),(2,.15,2),DARK)
  cube('Watch tower roof',(x,0,10.4),(8,8,.6),BRICK)
 cube('Causeway vehicle barrier',(0,-2.5,3.6),(12,.3,.3),RED)
 for x in (-50,-36,36,50):sphere('Lagoon scrub islet',(x,18,1.0),(6,4,1.6),GRASS)
 export('elephant_pass_causeway')
def vavuniya_tank():
 clear();cube('Vavuniya tank landscape',(0,0,.05),(100,86,.1),GRASS);cube('Vavuniya irrigation reservoir',(0,25,.15),(100,42,.2),TANK)
 for i in range(15):
  x=-56+i*8;y=-5+0.004*x*x;cube('Vavuniya earth bund segment',(x,y,2.0),(8.2,12,4),CORAL,.55);cube('Bund top rural track',(x,y-1,4.2),(8.2,4,.3),STONE,.05)
  cube('Stone water-face pitching',(x,y+5.9,1.25),(8,.3,2.2),STONE,.06)
 for x in (-16,16):
  cube('Vavuniya sluice tower',(x,4,4),(4.8,6,7),CORAL,.08);cube('Sluice outlet shadow',(x,7.2,3),(2,.12,3.8),DARK)
 cube('Tank overflow spillway',(-44,5,2.2),(10,8,.6),STONE)
 for x in range(-52,53,13):cyl('Bund palmyra palm trunk',(x,-11,5),.38,10,WOOD,12)
 export('vavuniya_tank_complex')
if __name__=='__main__':
 star_fort();gopuram();library();elephant_pass();star_fort(mannar=True);vavuniya_tank()
