"""Build reference-guided Sri Lankan landmark silhouettes for the map accuracy pass."""
import bpy, math, os
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'godot_client', 'assets', 'models'))

def mat(name, color, rough=.78):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Roughness'].default_value=rough
    return m
stone=mat('aged limestone',(.53,.48,.39)); white=mat('lime plaster',(.82,.78,.67)); roof=mat('terracotta',(.42,.12,.055)); dark=mat('deep openings',(.035,.028,.022)); gold=mat('temple gold',(.83,.56,.12),.34); red=mat('mosque brick red',(.62,.055,.035)); cream=mat('mosque ivory',(.93,.78,.55)); blue=mat('painted temple blue',(.09,.30,.68)); green=mat('tropical green',(.13,.30,.10));
granite=mat('weathered granite',(.37,.35,.30)); wood=mat('dark temple timber',(.24,.12,.055)); sand=mat('island sand',(.67,.58,.40));

def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
def cube(n,loc,dim,ma):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=n; o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(ma); return o
def cone(n,loc,r1,r2,depth,ma,v=24):
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r1, radius2=r2, depth=depth, location=loc); o=bpy.context.object; o.name=n; o.data.materials.append(ma); return o
def sphere(n,loc,scale,ma):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=loc); o=bpy.context.object; o.name=n; o.scale=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(ma); return o
def export(name):
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,name+'.glb'),export_format='GLB',export_apply=True,export_texcoords=True,export_normals=True)

def red_mosque():
    clear(); cube('Mosque plinth',(0,0,.4),(24,17,.8),stone); cube('Prayer hall',(0,0,5),(21,14,9),red)
    for x in (-7,-3.5,0,3.5,7):
        cube('Arched dark window',(x,-7.08,5),(2.2,.12,4.7),dark); cone('Window arch',(x,-7.08,7.35),1.1,0,1.3,cream,16)
    for x,y,r,h in [(-8,-4,2.4,5),(0,-4,3.4,7),(8,-4,2.4,5),(-8,4,2.4,5),(8,4,2.4,5)]:
        cone('Striped dome',(x,y,9+h*.32),r,r*.75,h*.64,cream,32); cone('Red dome cap',(x,y,9+h*.78),r*.48,.05,h*.32,red,32); cone('Finial',(x,y,9+h+1),.18,0,2,gold,12)
    for x in (-11,11): cube('Minaret shaft',(x,0,8),(2.1,2.1,16),red); cone('Minaret crown',(x,0,17),2.1,.2,2,cream,16)
    export('red_mosque')
def dondra():
    clear(); cube('Lighthouse rock plinth',(0,0,.5),(18,16,1),stone); cone('Octagonal lighthouse',(0,0,18),5.4,3.2,34,white,8); cube('Lantern gallery',(0,0,35),(7,7,1.2),dark); cone('Lantern roof',(0,0,37),4,0,3,roof,8)
    for z in range(5,32,5):
        for a in range(8):
            ang=math.tau*a/8; cube('Narrow tower window',(3.7*math.cos(ang),3.7*math.sin(ang),z),(.55,.18,1.25),dark)
    export('dondra_lighthouse')
def keerimalai():
    clear(); cube('Temple courtyard',(0,0,.4),(28,22,.8),stone); cube('Sanctum',(0,2,4),(12,11,7),white)
    for lev in range(6):
        w=11-lev*1.35; h=1.4; z=8+lev*1.35; cube('Colored gopuram tier',(0,-5,z),(w,3,h),[blue,white,roof,gold][lev%4])
    cone('Gopuram crown',(0,-5,17),2.8,.15,3,gold,4)
    for x in (-4,0,4): sphere('Temple kalasam',(x,-5,18),(.55,.55,1.1),gold)
    cube('Sacred spring tank',(0,-12,.6),(14,5,.5),blue); export('keerimalai_temple')
def dambulla():
    clear(); cube('Rock base',(0,0,1),(32,24,2),stone); sphere('Cave rock massif',(0,2,12),(15,11,12),stone)
    for x in (-7,0,7):
        cube('Cave porch',(x,-8,5),(7,2,7),dark); cone('Cave arch',(x,-8,8.5),3.5,0,4,stone,20)
        cube('Cave shrine facade',(x,-9.3,4),(4.5,.4,5),white); cone('Shrine roof',(x,-9.3,7),3,0,2,roof,4)
    for x in (-10,-5,0,5,10): cone('Pagoda finial',(x,-8,10),.5,0,2,gold,12)
    export('dambulla_cave_temple')
def yapahuwa():
    clear(); cube('Rock fortress plinth',(0,0,.5),(36,28,1),stone); cone('Yapahuwa monolith',(0,2,15),15,5,30,stone,32)
    for i in range(5):
        z=3+i*2.1; cube('Rock-cut stair flight',(0,-13+i*1.2,z),(8+i*1.7,3,1),stone)
        for x in (-4-i*.85,4+i*.85): cube('Stair balustrade',(x,-13+i*1.2,z+1),(.45,3,.8),white)
    cube('Summit palace',(0,0,30),(10,8,4),white); cone('Summit roof',(0,0,33),7,0,3,roof,4); export('yapahuwa_fortress')
def jetavanaramaya():
    clear(); cube('Stupa terrace',(0,0,.5),(32,32,1),stone); cone('Stupa bell',(0,0,18),14,4,35,roof,48); cone('Harmika',(0,0,37),3.2,2.2,3,white,4); cone('Spire',(0,0,44),2.1,.05,12,gold,16)
    for r in (12,15):
        for i in range(24):
            a=math.tau*i/24; cube('Terrace pillar',(r*math.cos(a),r*math.sin(a),1.7),(.35,.35,2.4),white)
    export('jetavanaramaya')
def koneswaram():
    clear(); cube('Swami Rock headland',(0,2,1),(34,22,2),stone); cube('Temple mandapa',(0,1,6),(15,12,9),white); cube('Gopuram base',(0,-5,8),(10,4,13),blue)
    for lev in range(7):
        w=9-lev*1.1; cube('Colorful gopuram tier',(0,-5,15+lev*1.7),(w,4,1.2),[blue,gold,white,red][lev%4])
        for x in (-w*.36,0,w*.36): sphere('Sculptural tier detail',(x,-7.15,15+lev*1.7),(.55,.35,.75),gold)
    cone('Temple crown',(0,-5,27),2.2,.05,3,gold,4); sphere('Shiva statue',(13,0,5),(2.4,2,4),gold); export('koneswaram_temple')
def muthiyangana():
    clear(); cube('Vihara grounds',(0,0,.5),(28,24,1),stone); cone('White stupa dome',(0,1,8),9,2,15,white,40); cone('Stupa spire',(0,1,17),1.5,.05,8,gold,20)
    cube('Image house',(0,-9,4),(12,5,7),white); cone('Tiled roof',(0,-9,8),8,0,3,roof,4)
    for x in (-4,4): cube('Entrance pillar',(x,-12,4),(.45,.45,7),gold)
    export('muthiyangana_vihara')
def saman():
    clear(); cube('Temple courtyard',(0,0,.5),(30,24,1),stone); cube('Devale hall',(0,0,5),(15,12,8),white); cone('Traditional tiled roof',(0,0,10),10,0,4,roof,4)
    for x in (-5,0,5): cube('Carved timber post',(x,-6,4),(.5,.5,7),gold)
    cube('Entrance pavilion',(0,-9,3),(8,5,5),white); cone('Pavilion roof',(0,-9,6),6,0,2,roof,4)
    for x in (-10,10): cone('Temple flag staff',(x,0,9),.25,.04,17,gold,12)
    export('saman_dewalaya')

def sri_lanka_parliament():
    clear(); cube('Waterfront island podium',(0,0,.7),(48,38,1.4),stone)
    for z,dims in [(3,(36,27,3)),(5.1,(31,23,1.4)),(6.7,(26,19,1.4)),(8.3,(21,15,1.4))]: cube('Stepped parliament roof',(0,0,z),dims,roof if z==3 else white)
    cube('Central chamber',(0,0,6),(15,12,7),white)
    for y in (-10,10):
        for x in range(-14,15,4): cube('Colonnade pier',(x,y,4.2),(.75,.75,5.3),gold)
    for x in (-20,20): cube('Long office wing',(x,0,3.8),(6,24,5.2),white)
    export('sri_lanka_parliament')

def weherahena():
    clear(); cube('Temple courtyard',(0,0,.5),(34,30,1),stone); cone('Large shrine dome',(0,1,11),12,2,21,roof,40); cone('Dome spire',(0,1,23),2,.05,7,gold,20)
    cube('Image house entrance',(0,-12,5),(14,5,9),white); cone('Entrance tiled roof',(0,-12,10),10,0,3,roof,4)
    for x in (-5,5): cube('Entrance pillar',(x,-15,4),(.6,.6,7),gold)
    export('weherahena_viharaya')

def nagadeepa():
    clear(); cube('Island vihara grounds',(0,0,.5),(32,26,1),sand); cone('White Nagadeepa dagoba',(0,1,8),9,2,15,white,40); cone('Stupa spire',(0,1,16),1.6,.05,8,gold,20)
    cube('Image house',(0,-10,4),(12,5,7),white); cone('Tiled shrine roof',(0,-10,8),8,0,3,roof,4)
    for x in (-8,8): cone('Sacred lamps',(x,1,3),.4,.15,4,gold,12)
    export('nagadeepa_viharaya')

def ambuluwawa():
    clear(); cone('Mountain summit',(0,0,14),28,5,28,green,48); cone('Tapered white tower',(0,0,40),4.4,2.4,48,white,32)
    for z in range(19,63,4):
        radius=4.5-(z-16)*.045; bpy.ops.mesh.primitive_torus_add(major_radius=radius,minor_radius=.22,major_segments=32,minor_segments=8,location=(0,0,z)); bpy.context.object.name='Spiral exterior stair'; bpy.context.object.data.materials.append(roof)
    for z in (22,31,40,49,58): cone('Tower viewing gallery',(0,0,z),4.8-z*.025,4.8-z*.025,.45,gold,24)
    cone('Tower pinnacle',(0,0,67),1.2,0,5,gold,16); export('ambuluwawa_tower')

def munneswaram():
    clear(); cube('Kovil courtyard',(0,0,.5),(34,28,1),stone); cube('Sanctum hall',(0,1,5),(17,14,8),white); cube('Entrance gopuram base',(0,-8,8),(11,5,14),blue)
    for lev in range(7):
        z=15+lev*1.6; w=10-lev*1.12; cube('Sculpted gopuram tier',(0,-8,z),(w,5,1.2),[blue,white,roof,gold][lev%4])
        for x in (-w*.32,0,w*.32): sphere('Tier deity figure',(x,-10.65,z),(.55,.35,.72),gold)
    cone('Gopuram crown',(0,-8,27),2,.05,3,gold,4); export('munneswaram_kovil')

def mihintale():
    clear(); cube('Sacred rock base',(0,0,1),(40,34,2),granite); cone('Mihintale Maha Seya',(0,4,13),12,2,24,white,40); cone('Stupa spire',(0,4,27),1.5,.04,8,gold,20)
    for i in range(9):
        y=-15+i*2.15; z=2+i*.8; width=9+i*1.5; cube('Stone pilgrimage stair',(0,y,z),(width,2.4,.7),stone)
        for x in (-width*.54,width*.54): cube('Carved stair balustrade',(x,y,z+1),(.5,2.2,1.2),white)
    for x in (-12,12): cube('Monastic pillar',(x,-3,6),(.6,.6,10),stone)
    export('mihintale_sacred_city')

def seruwawila():
    clear(); cube('Monastery terrace',(0,0,.5),(36,34,1),stone); cone('Mangala Maha Seya',(0,2,15),13,2,28,white,44); cone('Stupa spire',(0,2,31),1.7,.04,9,gold,20)
    for r in (14,18):
        for i in range(32):
            a=math.tau*i/32; cube('Stupa terrace post',(r*math.cos(a),r*math.sin(a),1.8),(.35,.35,2.4),white)
    cube('Vihara image house',(0,-15,4),(12,5,7),white); cone('Tiled roof',(0,-15,8),8,0,3,roof,4); export('seruwawila_viharaya')

def buduruwagala():
    clear(); cube('Rock and temple ground',(0,0,.5),(38,24,1),stone); cube('Vertical rock face',(0,5,14),(34,3,27),granite)
    sphere('Central Buddha head',(0,2.5,23),(2.3,.75,2.4),white); cube('Central Buddha body',(0,2.5,14),(4.5,1.4,13),white)
    for z in (10,18):
        for x in (-1.6,1.6): sphere('Central robe relief',(x,1.7,z),(1.2,.22,1.5),stone)
    for side in (-1,1):
        for xoff,z in ((7,12),(12,10),(7,19)):
            x=side*xoff; sphere('Bodhisattva head',(x,2.4,z+2),(1,.5,1.1),white); cube('Bodhisattva standing relief',(x,2.4,z-1),(1.9,.8,4.5),white); sphere('Relief halo',(x,3.1,z+2),(1.4,.2,1.5),gold)
    export('buduruwagala_rock_carvings')

def sri_pada():
    clear(); cone('Samanala mountain peak',(0,0,42),40,3,84,granite,48)
    for i in range(7):
        z=5+i*7; radius=34-i*4; bpy.ops.mesh.primitive_torus_add(major_radius=radius,minor_radius=1.0,major_segments=48,minor_segments=8,location=(0,0,z)); bpy.context.object.name='Forest pilgrimage contour'; bpy.context.object.data.materials.append(green)
    cube('Summit shrine',(0,0,84),(9,8,6),white); cone('Summit shrine roof',(0,0,89),7,0,4,roof,4); cone('Sacred summit pinnacle',(0,0,95),1,.02,8,gold,16); export('sri_pada_sacred_peak')

if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True)
    for build in (red_mosque,dondra,keerimalai,dambulla,yapahuwa,jetavanaramaya,koneswaram,muthiyangana,saman,sri_lanka_parliament,weherahena,nagadeepa,ambuluwawa,munneswaram,mihintale,seruwawila,buduruwagala,sri_pada): build()
