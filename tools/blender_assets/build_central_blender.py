import bpy, math, os
OUT=os.path.abspath(os.path.join(os.path.dirname(__file__), '..','..','godot_client','assets','models'))
def material(n,c,r=.7):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; return m
rock=material('Sigiriya red rock',(.37,.15,.07),.9); stone=material('Kandy stone',(.7,.62,.48),.8); roof=material('Kandyan tile',(.38,.1,.045),.75); gold=material('Temple gold',(.75,.48,.08),.3)
def clear():
 for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
def cube(n,l,s,m): bpy.ops.mesh.primitive_cube_add(location=l); o=bpy.context.object; o.name=n; o.scale=(s[0]/2,s[1]/2,s[2]/2); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m)
def cone(n,l,r,d,m,r2=0): bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=r,radius2=r2 or r,depth=d,location=l); o=bpy.context.object; o.name=n; o.data.materials.append(m)
def out(n): bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,n+'.glb'),export_format='GLB',export_texcoords=True,export_normals=True)
def sigiriya():
 clear(); cone('Lion Rock',(0,0,9),16,18,rock,r2=11); cone('Summit',(0,0,18),11,3,rock,r2=10); cube('Summit palace',(0,0,20),(11,8,2),stone)
 for x in (-5,5):
  for y in (-3,3): cube('Summit wall',(x,y,21),(1,1,2),stone)
 for i in range(8):
  a=i*math.tau/8; cube('Cliff stair',(13*math.cos(a),13*math.sin(a),5+i*.8),(1.2,3,.3),stone)
 out('sigiriya_rock')
def kandy():
 clear(); cube('Maligawa plinth',(0,0,1),(24,17,2),stone); cube('Temple hall',(0,0,5),(18,12,7),stone); cube('Veranda',(0,-7,4),(22,2,6),stone)
 for x in (-8,-4,0,4,8):
  for y in (-7,7): cone('Temple column',(x,y,4),.35,6,stone,16)
 for x in (-6,0,6): cube('Kandyan roof',(x,0,9),(7,13,1),roof)
 cone('Golden finial',(0,0,11),1.2,4,gold,r2=.1); out('kandy_maligawa')
if __name__=='__main__': sigiriya(); kandy()
