"""Reference-guided, mobile-scale landmark models for Uva Province."""
import bpy, math, os

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'godot_client', 'assets', 'models'))

def mat(name, color, rough=.82, metal=0.0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal
    return m

STONE=mat('Nine Arch warm grey masonry',(.48,.43,.35)); BRICK=mat('Weathered brick voussoirs',(.48,.25,.16)); MOSS=mat('Mossy valley stone',(.22,.31,.16)); RAIL=mat('Dark railway steel',(.14,.17,.18),.42,.65); SLEEPER=mat('Railway timber sleepers',(.24,.15,.09)); WHITE=mat('Badulla clock tower plaster',(.82,.78,.67)); TRIM=mat('Clock tower stone trim',(.43,.39,.31)); GOLD=mat('Shrine gilded details',(.76,.46,.08),.35,.4); TILE=mat('Kataragama terracotta roof',(.43,.16,.08)); wood=mat('Sacred tree timber',(.28,.16,.08)); FACE=mat('Clock dial ivory',(.93,.88,.72),.55); DARK=mat('Clock hands and markings',(.12,.12,.10),.5,.25); WATER=mat('Dunhinda water',(.10,.39,.54),.18,.18); CLIFF=mat('Dunhinda wet cliff',(.26,.29,.24)); FOREST=mat('Uva montane forest',(.10,.25,.09)); PATH=mat('Forest footpath',(.38,.30,.19)); SPRAY=mat('Waterfall mist',(.65,.78,.78),.2)

def clear(): bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def cube(n, loc, size, m, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=n; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m)
    if bevel:
        mod=o.modifiers.new('Soft worn edges','BEVEL'); mod.width=bevel; mod.segments=2
        o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return o
def cyl(n, loc, r, depth, m, v=24, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=depth,location=loc)
    else: bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r2,depth=depth,location=loc)
    o=bpy.context.object; o.name=n; o.data.materials.append(m); return o
def sphere(n,loc,scale,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=loc); o=bpy.context.object; o.name=n; o.scale=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def export(name):
    os.makedirs(OUT,exist_ok=True)
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH' or obj.data.uv_layers:
            continue
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(island_margin=0.02)
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,name+'.glb'),export_format='GLB',use_selection=True,export_apply=True,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_cameras=False,export_lights=False)

def arch_ring(name,cx,y,base,rx_outer,rz_outer,rx_inner,rz_inner,depth,material):
    # Half-annulus from springline to crown, extruded through the viaduct face.
    count=20; verts=[]
    for yy in (y-depth/2,y+depth/2):
        for rxx,rzz in ((rx_outer,rz_outer),(rx_inner,rz_inner)):
            for i in range(count+1):
                a=math.pi*i/count
                verts.append((cx+math.cos(a)*rxx,yy,base+math.sin(a)*rzz))
    layer=count+1; faces=[]
    for side in range(2):
        off=side*layer*2
        for i in range(count): faces.append((off+i,off+i+1,off+layer+i+1,off+layer+i))
    for i in range(count):
        # outer and intrados surfaces
        faces.append((i, i+1, layer*2+i+1, layer*2+i))
        faces.append((layer+i, layer*2+layer+i, layer*2+layer+i+1, layer+i+1))
    # Close only the two springline ends of the arch ring.
    faces.append((0,layer,layer*3,layer*2))
    faces.append((count,layer*2+count,layer*3+count,layer+count))
    mesh=bpy.data.meshes.new(name+' mesh'); mesh.from_pydata(verts,[],faces); mesh.materials.append(material); obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); return obj

def build_nine_arch():
    clear()
    # Ravine floor and lower green shoulders frame the masonry viaduct.
    cube('Valley floor',(0,0,-1),(116,42,2),FOREST)
    for side in (-1,1):
        for i in range(9):
            x=-48+i*12
            # Keep hills behind the abutments so gameplay approach shows the arches.
            cube('Mossy ravine shoulder',(x,side*25,2.4+(i%3)*.65),(14,8,6.5+(i%3)*1.2),MOSS,.8)
    # Ten substantial piers carry the nine full masonry arches.
    centers=[-45+i*11.25 for i in range(9)]
    for i,x in enumerate([-50]+[c+5.625 for c in centers]+[50]):
        height=8.5+(i%3)*1.2
        cube('Stone viaduct pier',(x,0,height/2),(2.5,10,height),STONE,.15)
        for y in (-5.15,5.15): cube('Pier cap course',(x,y,height-.3),(3.1,.35,.55),BRICK,.08)
    for i,cx in enumerate(centers):
        arch_ring('Nine Arch masonry opening %02d'%(i+1),cx,0,3.8,5.65,5.1,4.35,3.8,10.4,BRICK if i%2 else STONE)
    # Continuous spandrel wall and coping; the deck is gently curved in plan.
    cube('Viaduct parapet south',(0,-5.1,10.4),(104,.65,2.4),STONE,.12)
    cube('Viaduct parapet north',(0,5.1,10.4),(104,.65,2.4),STONE,.12)
    cube('Parapet coping south',(0,-5.1,11.65),(104,.9,.28),BRICK,.08)
    cube('Parapet coping north',(0,5.1,11.65),(104,.9,.28),BRICK,.08)
    cube('Railway ballast',(0,0,11.8),(104,7.8,.55),MOSS)
    for x in range(-50,52,2): cube('Timber railway sleeper',(x,0,12.15),(1.05,7.1,.24),SLEEPER)
    for y in (-1.25,1.25): cube('Continuous steel rail',(0,y,12.45),(106,.22,.30),RAIL,.06)
    for x in (-52,52): cube('Track approach embankment',(x,0,10.8),(10,9,3.5),MOSS,.4)
    # Tea shrubs and jungle canopy clumps on the shoulders (kept clear of arches).
    for side in (-1,1):
        for i in range(15):
            x=-50+i*7
            if -48 < x < 48: sphere('Valley tea and jungle canopy',(x,side*(18+(i%3)*2),7+(i%4)*.5),(3.0,2.5,2.2),FOREST)
    export('nine_arch_bridge')

def build_badulla_clock():
    clear(); cube('Clock tower plaza',(0,0,.25),(36,30,.5),STONE,.2)
    cube('Clock tower stepped plinth',(0,0,1.2),(9,9,1.8),TRIM,.2)
    cube('Clock tower square shaft',(0,0,8.0),(6.4,6.4,12.0),WHITE,.12)
    for z in (3.0,12.0):
        cube('Tower string course',(0,0,z),(7.2,7.2,.45),TRIM,.08)
    cube('Clock belfry stage',(0,0,14.4),(7.5,7.5,3.5),WHITE,.1)
    for z in (13.0,15.9): cube('Belfry cornice',(0,0,z),(8.2,8.2,.35),TRIM,.05)
    # Four dark louvered openings and inset clock faces with hands.
    for side in (-1,1):
        cube('Belfry louver opening',(0,side*3.82,14.5),(2.2,.12,1.55),DARK)
        for z in (13.85,14.15,14.45,14.75,15.05): cube('Belfry louver',(0,side*3.91,z),(2.1,.12,.08),TRIM)
        disk=cyl('Four face clock dial',(0,side*3.34,8.0),1.55,.18,FACE,48)
        # narrow hour markers; deliberately visible as cardinal ticks
        for idx in range(12):
            a=math.tau*idx/12
            cube('Clock hour marker',(math.sin(a)*1.25,side*3.46,8+math.cos(a)*1.25),(.09,.08,.24),DARK)
        cube('Clock minute hand',(0,side*3.48,8.32),(.10,.10,.95),DARK)
        hand=cube('Clock hour hand',(.32,side*3.49,7.95),(.68,.1,.12),DARK); hand.rotation_euler.y=side*.16
        sphere('Clock hand pin',(0,side*3.53,8),(.15,.08,.15),TRIM)
    # Pitched pyramidal cap built as a square truncated roof and finial.
    cube('Clock tower roof eaves',(0,0,16.35),(8.6,8.6,.38),TRIM,.08)
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=5.1,radius2=.35,depth=3.0,location=(0,0,18.0),rotation=(0,0,math.pi/4)); bpy.context.object.name='Clock tower pyramidal roof'; bpy.context.object.data.materials.append(TRIM)
    cyl('Clock tower roof finial',(0,0,19.8),.16,1.0,TRIM,12,.025)
    # Four low heritage lamp posts frame the plaza.
    for x in (-12,12):
        for y in (-10,10):
            cyl('Heritage plaza lamp post',(x,y,2.2),.12,3.8,DARK,12)
            sphere('Heritage lamp globe',(x,y,4.2),(.34,.34,.34),FACE)
    export('clock_tower_plaza')

def rock_mesh():
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(0,0,0)); o=bpy.context.object; o.name='Dunhinda fractured cliff face'; o.scale=(17,8,18); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(CLIFF)
    for p in o.data.polygons: p.use_smooth=False

def build_dunhinda():
    clear(); cube('Badulu Oya plunge pool',(0,0,.1),(54,34,.2),WATER)
    # Ravine walls frame a tall narrow fall and a widened foamy plunge.
    for side in (-1,1):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(side*20,5,11)); o=bpy.context.object; o.name='Dunhinda forest gorge wall'; o.scale=(11,15,17); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(CLIFF)
        for i in range(7):
            x=side*(15+i*1.3); y=8+(i%3)*2; z=8+(i%4)*4
            sphere('Gorge canopy',(x,y,z),(4.5,4,3.8),FOREST)
    rock_mesh()
    # Irregular stepped ledges and a falling water ribbon, about 64 m in real life,
    # compressed to a dramatic game-scale 32 m cliff.
    for z,w in ((17,7.5),(12,5.6),(7,4.2),(2,6.5)):
        cube('Waterfall rock lip',(0,-4,z),(w,2.0,.9),CLIFF,.35)
    cube('Dunhinda falling water veil',(0,-4,9.3),(3.2,.35,18.5),WATER,.15)
    sphere('Dunhinda bridal veil spray',(0,-4,1.5),(6.5,3.2,2.0),SPRAY)
    # Narrow visitor footpath, timber rail, and viewing ledge on one gorge side.
    for i in range(7):
        z=1.2+i*.65; x=-22+i*.9; y=-12+i*.5
        cube('Forest waterfall access stair',(x,y,z),(5,2.2,.35),PATH,.08)
    for x in (-23,-19):
        cube('Lookout platform', (x,-7,7),(7,5,.45),SLEEPER,.08)
        cube('Lookout railing',(x,-4.5,8),(7,.18,2),SLEEPER,.04)
    for i in range(8):
        x=-20+i*5
        sphere('Dunhinda rainforest crown',(x,13,16+(i%3)*2),(5,4,4),FOREST)
    export('waterfall_outpost')


def build_kataragama():
    clear()
    # Compressed sacred precinct: the principal Devalaya to the south, Kiri
    # Vehera to the north, and Menik Ganga along the western edge.
    cube('Kataragama sacred precinct',(0,0,.15),(74,72,.3),FOREST)
    cube('Menik Ganga ritual river',(-33,-1,.22),(8,76,.18),WATER)
    for y in range(-32,33,4):
        cube('River bathing ghat step',(-26,y,.45),(6,3,.35),STONE,.08)
    # Kiri Vehera: broad white hemispherical dome, square harmika and spire.
    cyl('Kiri Vehera circular platform',(4,-21,.75),13.5,1.1,STONE,64)
    profile=[(0,1.3),(2.0,1.55),(4.5,2.1),(7.5,3.4),(10.2,5.5),(11.4,7.7),(11.0,9.3),(9.0,11.0),(6.0,12.0),(2.0,12.5),(0,12.6)]
    verts=[]; faces=[]; seg=48
    for r,z in profile:
        for i in range(seg):
            a=math.tau*i/seg; verts.append((4+math.cos(a)*r,-21+math.sin(a)*r,z))
    for j in range(len(profile)-1):
        for i in range(seg):
            a=j*seg+i; b=j*seg+(i+1)%seg; c=(j+1)*seg+(i+1)%seg; d=(j+1)*seg+i; faces.append((a,b,c,d))
    mesh=bpy.data.meshes.new('Kiri Vehera dome mesh'); mesh.from_pydata(verts,[],faces); mesh.materials.append(WHITE); obj=bpy.data.objects.new('Kiri Vehera white hemispherical dome',mesh); bpy.context.collection.objects.link(obj)
    cube('Stupa harmika',(4,-21,13.2),(4.3,4.3,1.7),WHITE,.2)
    cube('Harmika railing',(4,-21,14.2),(5.4,5.4,.28),TRIM,.08)
    cyl('Kiri Vehera spire',(4,-21,18.3),.75,8.5,GOLD,16,.06)
    for z,r in ((15.2,1.4),(16.0,1.1),(16.8,.85),(17.6,.6)): cyl('Stupa spire rings',(4,-21,z),r,.22,GOLD,16,r*.92)
    # Main Ruhunu Maha Kataragama Devalaya and its yellow Wahalkada gateway.
    cube('Maha Devalaya raised court',(7,17,.75),(28,22,1.1),STONE,.18)
    cube('Maha Devalaya sanctum',(8,18,4.3),(17,13,6.2),WHITE,.12)
    cube('Sanctum low hipped roof',(8,18,7.8),(20,16,.8),TILE,.1)
    for x in (0,16):
        cube('Devalaya porch post',(x,10,3.6),(.7,.7,5.3),TRIM,.08)
    cube('Wahalkada cream gateway',(7,5,4.4),(17,2,7.2),WHITE,.12)
    cube('Wahalkada golden lintel',(7,3.8,8.3),(18,1.4,.65),GOLD,.1)
    cube('Wahalkada passage',(7,3.75,3.3),(4.2,.3,4.5),DARK)
    for x in (-1,15):
        cube('Wahalkada gate pier',(x,4,4.5),(2.4,2.6,8.5),GOLD,.12)
        for z in (2.1,3.1,4.1,5.1,6.1,7.1): sphere('Gateway ornament',(x,2.5,z),(.55,.28,.38),TRIM)
    # Sacred tree stand and courtyard flagpoles.
    cyl('Sacred Bodhi tree trunk',(-8,-2,7),1.0,13,wood,12)
    for i in range(8):
        a=i*math.tau/8; sphere('Bodhi canopy',(-8+math.cos(a)*5,-2+math.sin(a)*4,12+(i%3)),(5.5,4.5,3.6),FOREST)
    for x in (-18,22):
        cyl('Sacred precinct flag pole',(x,12,8),.12,15,TRIM,12)
        cube('Temple flag',(x+1,12,14.6),(2.0,.08,1.1),GOLD)
    export('kataragama_sacred_city')

if __name__=='__main__':
    build_nine_arch(); build_badulla_clock(); build_dunhinda(); build_kataragama()
