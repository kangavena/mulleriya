"""Reference-guided North Central Province landmarks."""
import bpy, math, os
OUT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','godot_client','assets','models'))
def M(n,c,r=.84,metal=0):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=r; p.inputs['Metallic'].default_value=metal; return m
STONE=M('Anuradhapura granite',(.46,.43,.37)); BRICK=M('Ancient burnt brick',(.47,.22,.12)); WHITE=M('Great stupa lime plaster',(.88,.85,.76)); GOLD=M('Stupa pinnacle gilding',(.78,.55,.18),.32,.42); GRASS=M('Dry zone grass',(.32,.33,.13)); WATER=M('Tissa Wewa water',(.06,.27,.34),.22,.1); WOOD=M('Tissa bund timber',(.28,.18,.10)); DARK=M('Ancient doorway shadow',(.08,.07,.05));
def clear(): bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def cube(n,l,s,m,bev=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=l); o=bpy.context.object; o.name=n; o.dimensions=s; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m)
 if bev:
  q=o.modifiers.new('Worn stone corners','BEVEL'); q.width=bev; q.segments=2; o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
 return o
def cyl(n,l,r,d,m,v=32,r2=None):
 if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d,location=l)
 else: bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r2,depth=d,location=l)
 o=bpy.context.object; o.name=n; o.data.materials.append(m); return o
def sphere(n,l,s,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=l); o=bpy.context.object; o.name=n; o.scale=s; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def export(n):
 os.makedirs(OUT,exist_ok=True); bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,n+'.glb'),export_format='GLB',use_selection=True,export_apply=True,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_cameras=False,export_lights=False)
def dome(n,cx,cy,base,rad,height,material):
 profile=[(0,0),(rad*.28,height*.05),(rad*.56,height*.18),(rad*.82,height*.43),(rad,height*.68),(rad*.98,height*.82),(rad*.84,height*.94),(rad*.58,height*.99),(rad*.24,height),(0,height)]
 verts=[]; faces=[]; seg=64
 for r,z in profile:
  for i in range(seg):
   a=math.tau*i/seg; verts.append((cx+math.cos(a)*r,cy+math.sin(a)*r,base+z))
 for j in range(len(profile)-1):
  for i in range(seg):
   a=j*seg+i;b=j*seg+(i+1)%seg;c=(j+1)*seg+(i+1)%seg;d=(j+1)*seg+i;faces.append((a,b,c,d))
 me=bpy.data.meshes.new(n+' mesh');me.from_pydata(verts,[],faces);me.materials.append(material);ob=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(ob)
def ruwanwelisaya():
 clear(); cube('Sacred stupa terrace',(0,0,.4),(76,70,.8),STONE,.3); cyl('Circular plinth',(0,0,1.05),30,.55,WHITE,96); cyl('Elephant wall footing',(0,0,1.5),28.5,.55,BRICK,96)
 # White hemispherical Mahathupa with clean rounded shoulder and square harmika.
 dome('Ruwanwelisaya hemispherical dome',0,0,1.7,25,31,WHITE)
 cyl('Stupa neck',(0,0,33.2),6.2,2.1,WHITE,64); cube('Harmika square relic chamber',(0,0,35.2),(9.5,9.5,3.8),WHITE,.15)
 for x in (-5.1,5.1): cube('Harmika railing',(x,0,37.1),(.4,10.4,.35),GOLD,.08)
 for y in (-5.1,5.1): cube('Harmika railing',(0,y,37.1),(10.4,.4,.35),GOLD,.08)
 cyl('Kotha pinnacle',(0,0,42),1.5,8.5,GOLD,24,.08); sphere('Chuda Manikya crest gem',(0,0,46.6),(.6,.6,.75),GOLD)
 for z,r in ((39,2.1),(40.2,1.8),(41.4,1.5),(42.6,1.15),(43.8,.85)): cyl('Pinnacle ring',(0,0,z),r,.25,GOLD,24,r*.93)
 # Sacred elephant wall: representative life-size figures repeat around the circular precinct.
 for i in range(40):
  a=math.tau*i/40; x=math.cos(a)*27.1; y=math.sin(a)*27.1; yaw=-a
  body=sphere('Elephant frieze body',(x,y,2.5),(1.15,.62,.95),STONE); body.rotation_euler.z=yaw
  head=sphere('Elephant frieze head',(x+math.cos(a)*.8,y+math.sin(a)*.8,2.45),(.55,.48,.62),STONE)
  for s in (-1,1): cyl('Elephant ivory tusk',(x+math.cos(a)*1.1+s*.18,y+math.sin(a)*1.1,2.3),.12,.65,WHITE,10,.015)
 # Outer processional wall and four directional gateways.
 for y in (-34,34): cube('Processional terrace balustrade',(0,y,2.0),(72,.65,2.2),WHITE,.08)
 for x in (-37,37): cube('Processional terrace balustrade',(x,0,2.0),(.65,68,2.2),WHITE,.08)
 for x,y in ((0,-34),(0,34),(-37,0),(37,0)):
  cube('Stupa terrace gateway',(x,y,4.0),(8,2,5.5),STONE,.12)
  cube('Gateway passage',(x,y-(1 if y<0 else -1),3.7),(3,.25,3.8),DARK)
 export('ruwanwelisaya_great_stupa')
def tissa_wewa():
 clear(); cube('Anuradhapura dry zone ground',(0,0,.05),(130,90,.1),GRASS); cube('Tissa Wewa reservoir',(0,25,.15),(130,42,.2),WATER)
 # Gently bowed earthen bund with broad crest road and water-side revetment.
 for i in range(17):
  x=-64+i*8; y=-4+0.006*x*x; cube('Curved earthen tank bund',(x,y,2.1),(8.2,13,4.2),STONE,.65); cube('Bund crest road',(x,y-1,4.4),(8.2,5,.35),BRICK,.08)
  cube('Water-facing stone pitching',(x,y+6.3,1.4),(8.1,.4,2.6),STONE,.12)
 # Principal sluice towers, outlet channels, spillway and control markers.
 for x in (-22,22):
  cube('Twin sluice gate chamber',(x,5,4.4),(5,7,8),STONE,.12); cube('Sluice arch opening',(x,8.6,3.3),(2.3,.15,4.8),DARK)
  for z in (2.1,3.1,4.1): cube('Sluice iron gate bar',(x,8.7,z),(2.1,.2,.16),WOOD)
  cube('Irrigation outlet channel',(x,0,.7),(3,18,.35),WATER)
 cube('Bund spillway crest',(-43,6,2.3),(10,8,.7),STONE,.1)
 for x in (-48,-46,-44,-42,-40): cube('Spillway divider pier',(x,6,3.5),(.35,8,2.5),STONE)
 for x in range(-60,61,15): cyl('Bund roadside rain tree trunk',(x,-12,6),.5,12,WOOD,12)
 export('tissa_wewa_complex')
def polonnaruwa():
 clear(); cube('Polonnaruwa royal citadel precinct',(0,0,.3),(78,68,.6),GRASS,.15)
 # Parakramabahu palace block: storied burnt-brick perimeter walls and recessed bays.
 cube('Royal Palace lower platform',(0,1,1.0),(34,29,1.4),STONE,.12)
 for z,width,height in ((4.7,30,7.0),(11.3,25,5.8),(16.4,18,4.2)):
  for x in (-width/2,width/2): cube('Palace tall brick wall',(x,1,z),(2,26,height),BRICK,.08)
  for y in (-12,14): cube('Palace cross wall',(0,y,z),(width,2,height),BRICK,.08)
 # Repeated wall recesses and large central doorway.
 for x in range(-12,13,4):
  for y in (-14,16):
   if y== -14 and abs(x)<3: continue
   cube('Royal palace recessed window',(x,y,7.5),(1.5,.15,4.0),DARK)
 cube('Palace main doorway',(0,-14,5.5),(5,.2,6),DARK)
 for x in (-2.8,2.8): cube('Palace doorway jamb',(x,-14.2,5.5),(.45,.5,6.6),STONE)
 # Adjacent audience hall with moonstone steps, lion stair guardians and carved pillars.
 cube('Council chamber stepped stone base',(0,29,1.0),(36,17,1.8),STONE,.12)
 cube('Audience hall upper terrace',(0,29,2.1),(32,13,.5),BRICK,.08)
 for x in range(-13,14,4):
  for y in (24,34):
   cyl('Audience hall carved granite column',(x,y,5.3),.38,6.1,STONE,12)
   cyl('Pillar capital',(x,y,8.4),.72,.55,STONE,12)
 cube('Council chamber roof beams',(0,29,8.8),(33,12,.55),STONE)
 cube('Audience hall cornice',(0,29,9.3),(35,14,.45),BRICK)
 # Three ceremonial flights and flanking balustrades.
 for i in range(7): cube('Audience hall stair tread',(0,18-i*1.1,2.7-i*.23),(10,1.2,.35),STONE,.04)
 for x in (-6,6):
  for i in range(5): cyl('Stair balustrade lion',(x,18-i*1.25,3.0-i*.22),.55,.9,STONE,12,.3)
 # Ruined walawwa and sacred vatadage-like stupa mound at rear corner.
 for x,y in ((-27,19),(27,19),(-27,-22)):
  cube('Court shrine plinth',(x,y,.9),(12,10,1.3),STONE,.1); cube('Court shrine cella',(x,y,3.6),(8,6,5.2),BRICK,.08); cube('Shrine lintel',(x,y-3.1,6.3),(9,.5,.5),STONE)
 export('polonnaruwa_royal_citadel')
if __name__=='__main__': ruwanwelisaya(); tissa_wewa(); polonnaruwa()
