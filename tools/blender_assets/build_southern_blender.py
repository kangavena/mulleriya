"""Low-poly PBR Southern Province architecture for the Godot world."""
import bpy, math, os
from mathutils import Vector

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "godot_client", "assets", "models"))

def mat(name, color, rough=.7):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF"); bs.inputs["Base Color"].default_value=(*color,1); bs.inputs["Roughness"].default_value=rough
    return m

stone=mat("Galle fort limestone",(.60,.54,.43),.86)
white=mat("Lighthouse stucco",(.92,.9,.82),.58)
roof=mat("Clay roof",(.38,.12,.07),.75)
wood=mat("Camp timber",(.28,.13,.06),.82)
dark=mat("Fort openings",(.08,.07,.055),.9)
metal=mat("Lighthouse metal",(.18,.20,.21),.4)
glass=mat("Lantern glass",(.15,.38,.48),.18)
grass=mat("Fort lawn",(.18,.38,.12),.9)

def clear():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
def cube(n, loc, scale, material, bevel=0):
    bpy.ops.mesh.primitive_cube_add(location=loc); o=bpy.context.object; o.name=n; o.scale=(scale[0]/2,scale[1]/2,scale[2]/2); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("worn edges","BEVEL"); mod.width=bevel; mod.segments=2
    return o
def cyl(n, loc, r, depth, material, vertices=24, r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r, radius2=r if r2 is None else r2, depth=depth, location=loc); o=bpy.context.object; o.name=n; o.data.materials.append(material); return o
def export(name):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,name+".blend")) if False else None
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,name+".glb"),export_format="GLB",export_texcoords=True,export_normals=True)

def fort():
    clear()
    cube("Fort foundation",(0,0,.4),(42,34,.8),stone,.2)
    cube("Fort lawn",(0,0,.86),(36,28,.15),grass)
    for x,y in [(-18,-14),(-18,14),(18,-14),(18,14)]:
        cyl("Bastion",(x,y,3.8),6.2,6.8,stone,32)
        cyl("Bastion cap",(x,y,7.35),6.6,.45,stone,32)
    for x in (-12,-4,4,12):
        cube("Sea-facing rampart",(x,-15.0,4.0),(7.5,2.4,6.3),stone,.16)
        cube("Arched opening",(x,-16.25,3.2),(3.2,.18,3.7),dark)
    cube("Land rampart",(0,15,4),(30,2.4,6.3),stone,.16)
    cube("Fort gate",(0,-16,5.4),(7,2.8,8.5),stone,.18)
    cube("Gate opening",(0,-17.5,4.5),(3.4,.2,5.6),dark)
    for x in (-15,-10,-5,0,5,10,15):
        cyl("Merlon",(x,16.7,7.6),.55,2.0,stone,8)
    export("galle_fort_bastion")

def lighthouse():
    clear()
    cyl("Lighthouse tower",(0,0,10),4.4,20,white,32,r2=3.25)
    for z in (2,6,10,14,18): cyl("Stone band",(0,0,z),4.5 if z<18 else 3.4,.22,stone,32,r2=4.0 if z<18 else 3.2)
    cyl("Lantern gallery",(0,0,20.5),4.0,.55,metal,32)
    cyl("Lantern glass",(0,0,22.0),3.2,2.4,glass,24)
    cyl("Lantern roof",(0,0,23.5),3.7,1.3,metal,32,r2=.25)
    for i in range(8):
        a=i*math.tau/8; cube("Gallery rail",(4.0*math.cos(a),4.0*math.sin(a),20.9),(.14,.14,1.2),metal)
    cube("Lighthouse base",(0,0,.35),(12,12,.7),stone,.2)
    export("lighthouse")

def star_fort():
    clear()
    cube("Matara moat foundation", (0,0,.25), (34,30,.5), stone)
    for i in range(5):
        a=i*math.tau/5+math.pi/2
        x,y=12*math.cos(a),12*math.sin(a)
        cyl("Star Fort bastion",(x,y,3.8),4.4,6.6,stone,6)
    for x in (-8,0,8):
        cube("Star Fort curtain",(x,-12,3.6),(7.5,2.2,6.2),stone,.12)
        cube("Star Fort embrasure",(x,-13.15,3.2),(2.3,.16,2.4),dark)
    cube("Star Fort gate",(0,-14,4.0),(6,2.8,7.2),stone,.16)
    cube("Gate passage",(0,-15.5,3.7),(2.5,.18,4.5),dark)
    for i in range(20):
        a=i*math.tau/20; cube("Moat rail",(15*math.cos(a),15*math.sin(a),.8),(.16,.16,1.4),metal)
    export("matara_star_fort")

def hambantota():
    clear()
    cube("Harbor apron",(0,0,.2),(44,30,.4),stone)
    cube("Quay",(0,-12,.55),(42,3,.7),metal)
    for x in (-15,-5,5,15):
        cube("Cargo warehouse",(x,3,4),(8,12,7),white,.18)
        for z in (2.5,5.5): cube("Warehouse band",(x,-3.1,z),(7.2,.15,.22),metal)
    for x in (-15,0,15):
        cube("Gantry leg",(x,-8,6),(1,1,11),metal)
        cube("Gantry boom",(x,-3,11),(1,12,1),metal)
        cube("Gantry trolley",(x,-9,10),(2,2,1.2),glass)
    for x in range(-18,19,3): cube("Quay bollard",(x,-14,1.2),(.35,.35,1.2),metal)
    export("hambantota_port")

def yala():
    clear()
    cube("Yala camp platform",(0,0,.35),(28,22,.7),stone)
    cube("Watchtower base",(0,0,1.2),(5,5,1.0),wood)
    for x in (-2,2):
        for y in (-2,2): cube("Tower post",(x,y,7),(.35,.35,12),wood)
    cube("Watchtower deck",(0,0,12.7),(7,7,.55),wood)
    cube("Watchtower hut",(0,0,15),(5.5,5.5,4.2),wood,.12)
    cube("Hut roof",(0,0,17.4),(7,7,.45),roof,.08)
    for x,y in [(-9,-7),(9,-7),(-9,7),(9,7)]:
        cube("Camp tent",(x,y,2.2),(5,4,3.5),white,.15)
        cube("Tent roof",(x,y,4.2),(5.8,4.8,.3),roof,.08)
    export("yala_frontier_camp")

if __name__ == "__main__":
    fort(); lighthouse(); star_fort(); hambantota(); yala()
