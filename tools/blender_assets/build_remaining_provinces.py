"""Procedural detail pass for the remaining province landmark silhouettes."""
import bpy, math, os
OUT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','godot_client','assets','models'))
def M(n,c,r=.75):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; return m
stone=M('weathered stone',(.48,.43,.34)); white=M('stucco',(.82,.78,.67)); roof=M('tile',(.35,.09,.04)); dark=M('opening',(.06,.05,.04)); green=M('forest',(.12,.30,.08)); blue=M('water',(.06,.26,.34)); gold=M('gold',(.76,.46,.08),.3); wood=M('timber',(.25,.11,.05)); steel=M('steel',(.2,.22,.24),.4)
def clear():
 for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
def box(n,l,s,m):
 bpy.ops.mesh.primitive_cube_add(location=l); o=bpy.context.object; o.name=n; o.scale=(s[0]/2,s[1]/2,s[2]/2); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m)
def cyl(n,l,r,d,m,v=24,r2=None):
 bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r if r2 is None else r2,depth=d,location=l); o=bpy.context.object; o.name=n; o.data.materials.append(m)
def export(n): bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,n+'.glb'),export_format='GLB',export_texcoords=True,export_normals=True)
def fort(n='jaffna_fort'):
 clear(); box('Fort base',(0,0,.4),(40,32,.8),stone)
 for i in range(4):
  a=math.pi/4+i*math.pi/2; cyl('Bastion',(14*math.cos(a),14*math.sin(a),4),5.5,7,stone,6)
 box('Fort gate',(0,-15,4),(7,3,7),white); box('Gate opening',(0,-16.6,3.8),(3,.2,4.7),dark)
 for x in range(-12,13,4): box('Rampart',(x,15,4),(3.5,2.4,6),stone); box('Slit',(x,13.7,4),(1,.1,2.4),dark)
 export(n)
def gopuram():
 clear(); box('Temple plinth',(0,0,.5),(18,14,1),stone); box('Temple hall',(0,1,5),(12,9,8),white)
 for level in range(6):
  w=10-level*1.35; box('Gopuram tier',(0,-4,9+level*1.4),(w,2.8,1.1),roof)
 for x in (-4,0,4):
  for z in (3,6): cyl('Temple ornament',(x,-5,z),.4,1.4,gold,12)
 export('nallur_gopuram')
def library():
 clear(); box('Library plinth',(0,0,.5),(25,16,1),stone); box('Library wings',(0,1,5),(22,12,8),white); cyl('Library dome',(0,1,10),5.2,3.8,white,32,r2=3.0); cyl('Dome finial',(0,1,13),.6,2,gold,16,r2=.1)
 for x in range(-8,9,4): box('Window',(x,-5.1,5),(2,.15,3.5),dark)
 export('jaffna_library')
def bridge(n='bridge_checkpoint'):
 clear(); box('Bridge deck',(0,0,5),(38,6,1),stone)
 for x in range(-16,17,4): cyl('Arch pier',(x,0,2),1.0,4,stone,16); box('Rail',(x,3.1,6),(3.5,.25,1),steel)
 for x in range(-15,16,5): box('Arch opening',(x,0,3),(3,.2,2.5),dark)
 export(n)
def tank():
 clear(); box('Tank bund',(0,0,.5),(42,10,1),stone); box('Water',(0,8,.35),(42,18,.2),blue)
 for x in range(-18,19,4): box('Bund marker',(x,1,1.3),(.25,2,.8),stone)
 export('wewa_bund')
def stupa(n='stupa_complex'):
 clear(); box('Stupa plaza',(0,0,.4),(28,24,.8),stone); cyl('Stupa',(0,0,7),8,12,white,48,r2=1.5); cyl('Spire',(0,0,15),1.2,7,gold,24,r2=.1)
 for i in range(16):
  a=i*math.tau/16; cyl('Vihara pillar',(10*math.cos(a),10*math.sin(a),2),.2,3,white,12)
 export(n)
def tower(n):
 clear(); box('Tower plaza',(0,0,.4),(20,18,.8),stone); box('Tower body',(0,0,7),(8,8,13),stone); cyl('Clock face',(0,-4.1,8),2.2,.2,white,24); cyl('Roof',(0,0,15),4,2,roof,4,r2=.1); export(n)
def watch(n):
 clear(); box('Forest base',(0,0,.4),(24,20,.8),green)
 for x in (-2,2):
  for y in (-2,2): box('Timber post',(x,y,6),(.35,.35,11),wood)
 box('Watch deck',(0,0,12),(7,7,.5),wood); box('Watch hut',(0,0,15),(5,5,4),wood); box('Roof',(0,0,17.2),(6,6,.4),roof); export(n)
def citadel():
 clear(); box('Ancient plaza',(0,0,.4),(34,26,.8),stone)
 for x in (-10,0,10): box('Ancient wall',(x,0,3),(7,3,5),stone); box('Carved opening',(x,-1.6,3),(2,.1,2.6),dark)
 cyl('Citadel stupa',(0,7,5),5,8,white,40,r2=1); export('ancient_citadel')
def wind():
 clear(); box('Wind farm ground',(0,0,.2),(40,30,.4),green)
 for x in (-12,0,12): cyl('Turbine mast',(x,0,8),.35,16,white,16,r2=.15); cyl('Rotor',(x,-.4,16),2.2,.2,steel,16)
 export('wind_turbine_farm')
def tea():
 clear(); box('Tea estate base',(0,0,.4),(30,24,.8),green); box('Tea factory',(0,0,5),(16,10,8),stone); box('Factory roof',(0,0,10),(19,13,.8),roof)
 for x in (-6,0,6): cyl('Factory chimney',(x,2,13),.8,7,stone,20,r2=.45)
 for x in range(-12,13,4): box('Tea bush',(x,8,.9),(2.2,2.2,1.4),green)
 export('tea_factory_tower')
def oil():
 clear(); box('Tank farm apron',(0,0,.25),(36,28,.5),stone)
 for x,y in [(-10,-7),(0,-7),(10,-7),(-10,7),(0,7),(10,7)]:
  cyl('Oil tank',(x,y,5),4.3,9,steel,32); cyl('Tank roof',(x,y,9.7),4.3,1,steel,32,r2=.2)
 export('oil_tank_farm')
def gem():
 clear(); box('Gem pit ground',(0,0,.25),(28,22,.5),stone)
 for x in (-7,0,7): cyl('Gem pit',(x,0,1.5),3.2,2,dark,24); box('Pit shelter',(x,5,3),(5,4,4),wood); box('Shelter roof',(x,5,5.3),(6,5,.3),roof)
 export('gem_pit_camp')
def arch():
 clear(); box('Rail embankment',(0,0,.35),(38,12,.7),stone)
 for x in range(-15,16,5):
  for z in (2,5): cyl('Nine Arch pier',(x,0,z),1.2,4,stone,20)
  box('Arch span',(x,0,6),(5,3,1),stone)
 box('Rail track',(0,0,7),(38,2,.4),steel); export('nine_arch_bridge')
def athugala():
 clear(); box('Athugala plaza',(0,0,.4),(30,24,.8),stone); cyl('Elephant Rock',(0,0,8),12,16,stone,32,r2=3); cyl('Shrine',(0,0,16),2,3,white,24,r2=1); export('athugala_monolith')
def falls():
 clear(); box('Waterfall gorge',(0,0,.3),(28,22,.6),stone); box('Cliff',(0,6,9),(14,4,18),stone); box('Water cascade',(0,3,4),(3,.3,8),blue); box('Lookout',(0,-6,5),(8,5,.5),wood); export('waterfall_outpost')
def main():
 fort(); gopuram(); library(); bridge(); tank(); stupa(); tower('clock_tower_plaza'); tower('ratnapura_clock_tower'); watch('jungle_watchtower'); citadel(); wind(); tea(); oil(); gem(); arch(); athugala(); falls()
if __name__=='__main__': main()
