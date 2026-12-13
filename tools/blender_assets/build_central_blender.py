"""Build three Central Province landmark GLBs from architectural references.

The dimensions are intentionally gameplay scale. Materials are exported with
the GLB, then optimize_landmark_glbs.py adds packed PBR map tiles and batches
same-material geometry for the Compatibility renderer.
"""
import bpy
import math
import os
import random

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'godot_client', 'assets', 'models'))


def mat(name, color, roughness=.78, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    shader = m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1.0)
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Metallic'].default_value = metallic
    return m


ROCK = mat('Sigiriya weathered iron-rich stone', (.43, .19, .095), .94)
ROCK_LIGHT = mat('Sigiriya sunlit stone', (.57, .31, .17), .92)
BRICK = mat('Ancient burnt brick', (.48, .19, .105), .88)
BRICK_EDGE = mat('Old brick coping', (.66, .35, .22), .9)
GARDEN = mat('Garden grass', (.14, .29, .095), .96)
WATER = mat('Garden pool water', (.025, .24, .29), .2, .15)
WHITE = mat('Maligawa lime plaster', (.83, .77, .63), .82)
GRANITE = mat('Kandyan granite base', (.43, .42, .37), .9)
TIMBER = mat('Carved dark timber', (.24, .095, .045), .72)
TILE = mat('Hand laid terracotta roof tile', (.48, .14, .075), .84)
GOLD = mat('Temple gilded canopy', (.83, .53, .13), .32, .68)
SHADOW = mat('Deep window recess', (.08, .055, .04), .96)
FACTORY = mat('Pedro factory painted masonry', (.72, .74, .67), .88)
METAL = mat('Tea factory corrugated iron', (.27, .32, .31), .65, .34)
CHIMNEY = mat('Tea factory brick chimney', (.48, .25, .17), .9)
TEA = mat('Tea estate clipped bushes', (.13, .32, .11), .93)
PATH = mat('Estate stone path', (.49, .43, .33), .9)


def reset():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)


def cube(name, loc, size, material, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod = o.modifiers.new('Worn masonry edges', 'BEVEL')
        mod.width = bevel
        mod.segments = 2
        o.modifiers.new('Weighted corner normals', 'WEIGHTED_NORMAL')
    return o


def cylinder(name, loc, radius, depth, material, vertices=16, radius2=None):
    if radius2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=radius2, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    return o


def sphere(name, loc, scale, material, segments=16, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o


def gable_roof(name, x, y, z, width, depth, rise, material):
    # A true pitched cross-section, with ridge running along the building depth.
    verts = [
        (x-width/2, y-depth/2, z), (x+width/2, y-depth/2, z), (x, y-depth/2, z+rise),
        (x-width/2, y+depth/2, z), (x+width/2, y+depth/2, z), (x, y+depth/2, z+rise),
    ]
    faces = [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (2, 1, 4, 5), (0, 3, 4, 1)]
    mesh = bpy.data.meshes.new(name + ' mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def window(name, x, y, z, width=1.1, height=2.1, material=FACTORY, frame=TIMBER):
    cube(name + ' recess', (x, y, z), (width, .16, height), SHADOW, .04)
    for dx in (-width/2-.07, width/2+.07):
        cube(name + ' jamb', (x+dx, y-.11, z), (.13, .16, height+.25), frame)
    cube(name + ' sill', (x, y-.12, z-height/2-.05), (width+.28, .24, .15), frame)
    cube(name + ' lintel', (x, y-.12, z+height/2+.05), (width+.28, .24, .15), frame)


def export(name):
    os.makedirs(OUT, exist_ok=True)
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
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name+'.glb'), export_format='GLB', use_selection=True,
                              export_apply=True, export_materials='EXPORT', export_texcoords=True,
                              export_normals=True, export_cameras=False, export_lights=False)


def build_sigiriya():
    reset()
    # Formal water gardens and moats at the rock's foot: paired axial pools,
    # low retaining walls, terraces, and a central approach.
    cube('Lower water garden court', (0, 0, .18), (72, 64, .36), GARDEN)
    cube('North moat', (0, 24, .28), (66, 3.2, .35), WATER)
    cube('South moat', (0, -25, .28), (66, 3.2, .35), WATER)
    for side in (-1, 1):
        cube('Symmetric long garden pool', (side*18, 8, .38), (8, 24, .24), WATER)
        cube('Cross garden pool', (side*18, -9, .38), (17, 5, .24), WATER)
        for x in (side*12, side*24):
            cube('Water garden terrace wall', (x, 0, .72), (.6, 34, 1.0), BRICK_EDGE)
        for y in (-15, 15):
            cube('Garden enclosure wall', (side*18, y, .65), (13, .55, .8), BRICK)
    for y in (-31, 31):
        cube('Outer garden rampart', (0, y, .85), (70, .8, 1.4), BRICK)
    cube('Central causeway', (0, -19, .47), (9, 15, .26), PATH)

    # Irregular broad-based monolith with steep battered sides and a flat palace
    # plateau. Ring perturbation makes the silhouette rock-like, not conical.
    random.seed(177)
    rings = [(0.8, 20.0, 16.4), (2.5, 19.0, 15.5), (5.0, 18.2, 14.8),
             (17.0, 16.8, 13.7), (25.5, 15.2, 12.5), (31.5, 14.2, 11.7), (32.4, 14.0, 11.5)]
    count = 64
    verts = []
    for ri, (z, rx, ry) in enumerate(rings):
        for i in range(count):
            a = math.tau*i/count
            jitter = 1.0 + .045*math.sin(3*a+ri*.7) + .025*math.sin(7*a-ri*.5) + random.uniform(-.012,.012)
            verts.append((math.cos(a)*rx*jitter, math.sin(a)*ry*jitter, z))
    faces = []
    for r in range(len(rings)-1):
        for i in range(count):
            a=r*count+i; b=r*count+(i+1)%count
            faces.append((a,b,b+count,a+count))
    faces.append(tuple((len(rings)-1)*count+i for i in range(count)))
    mesh=bpy.data.meshes.new('Sigiriya monolith stratified mesh');mesh.from_pydata(verts,[],faces);mesh.materials.append(ROCK);mesh.materials.append(ROCK_LIGHT)
    rock=bpy.data.objects.new('Lion Rock steep weathered monolith',mesh);bpy.context.collection.objects.link(rock)
    for poly in mesh.polygons:
        poly.material_index=1 if random.random()<.12 else 0
        poly.use_smooth=True

    # Lion-paw terrace at the north gateway, the defining lower cliff feature.
    for side in (-1,1):
        x=side*4.25
        cube('Lion paw terrace plinth',(x,-13.7,10.6),(5.5,3.8,2.1),BRICK_EDGE,.22)
        sphere('Carved lion paw',(x,-15.0,11.8),(2.0,1.35,1.15),BRICK_EDGE)
        for toe in (-1,0,1):
            sphere('Lion paw toe',(x+toe*1.05,-15.9,11.15),(.56,.72,.56),BRICK_EDGE,12,8)
    cube('Lion gate threshold',(0,-14.5,12.2),(8.2,2.5,1.0),BRICK)
    # Long stair runs, two switchbacks and side parapets climbing the rock face.
    for run in range(3):
        y0=-13.2+run*7.4; z0=13.0+run*6.0; direction=1 if run%2==0 else -1
        for i in range(18):
            x=direction*(-4.0+i*.46) if direction>0 else direction*(4.0-i*.46)
            cube('Cliff stair riser',(x,y0+i*.37,z0+i*.32),(1.2,.48,.26),BRICK_EDGE)
        for side in (-1,1): cube('Stairway parapet',(side*4.8,y0+3.1,z0+2.6),(.45,7.2,.75),BRICK)

    # Summit palace foundations, courtyards, cistern and low defensive walls.
    cube('Summit palace courtyard',(0,0,33.05),(18.5,15.2,.38),BRICK_EDGE)
    for x,y,w,d in [(-5,-3,6,6),(4,-3,5,6),(-5,4,7,3),(4,4,6,3)]:
        cube('Summit palace brick foundation',(x,y,33.55),(w,d,.65),BRICK)
    for x,y,w,d in [(-8,0,.7,14),(8,0,.7,14),(0,7.1,17,.7),(0,-7.1,17,.7)]:
        cube('Summit parapet ruin',(x,y,34.1),(w,d,1.0),BRICK_EDGE)
    cube('Summit royal cistern',(0,1,33.45),(3.8,5.5,.18),WATER)
    for x in (-1.9,1.9): cube('Cistern dressed stone rim',(x,1,33.75),(.28,6,.45),BRICK_EDGE)
    for y in (-1.9,3.9): cube('Cistern dressed stone rim',(0,y,33.75),(4.1,.28,.45),BRICK_EDGE)
    export('sigiriya_rock')


def build_kandy_maligawa():
    reset()
    # Granite platform and court, kept rectangular like the palace precinct.
    cube('Dalada Maligawa raised granite court',(0,0,.55),(54,42,1.1),GRANITE,.3)
    cube('Inner court paving',(0,-1,1.14),(47,35,.18),WHITE)
    # Perimeter wall and rhythmic square piers, with a principal lake-facing gate.
    for x in (-25,25):
        cube('White precinct wall',(x,0,2.35),(.8,37,2.4),WHITE)
        for y in range(-17,19,4): cube('Wall pier',(x,y,3.35),(1.35,.9,4.0),GRANITE,.08)
    for y in (-19,19):
        for x in range(-24,25,4):
            if y==-19 and abs(x)<5: continue
            cube('Courtyard boundary wall',(x,y,2.2),(3.9,.7,2.0),WHITE)
            cube('Wall pier cap',(x,y,3.35),(1.15,1.0,.38),GRANITE)
    # Sacred shrine: granite lower plinth, pale plastered walls, carved timber
    # doorways, deep verandah, and overlapping Kandyan red-tile roof tiers.
    cube('Main shrine granite moulded base',(4,1,2.0),(24,17,1.6),GRANITE,.15)
    cube('Main shrine white sanctuary',(4,1,6.1),(20,13,7.0),WHITE,.1)
    cube('Lake-facing timber verandah',(4,-6.5,4.6),(22,2.0,5.3),TIMBER)
    cube('Main shrine verandah floor',(4,-6.8,2.95),(24,3.0,.55),GRANITE)
    for x in range(-5,14,3):
        cylinder('Carved verandah timber pillar',(x,-7.0,5.3),.24,4.7,TIMBER,12)
        sphere('Carved pillar capital',(x,-7.0,7.6),(.42,.42,.3),GOLD,12,8)
    for x in (-2,2,6,10): window('Sanctuary window',x,-5.62,6.1,1.1,2.2,WHITE,TIMBER)
    # stacked, broad overhanging pitched roofs and ridge ornaments
    gable_roof('Lower terracotta roof',4,1,9.45,25,18,3.5,TILE)
    gable_roof('Upper terracotta roof',4,1,12.4,19,13.5,3.0,TILE)
    gable_roof('Sanctum upper roof',4,1,14.95,12,9.5,2.2,TILE)
    cylinder('Roof ridge timber',(4,1,17.4),.22,17,TIMBER,12)
    for x in (-7.5,15.5):
        cube('Carved gable fascia',(x,1,11),(0.28,17,2.0),TIMBER)
        for z in (10.4,11.2,12.0): cube('Kandyan gable trim',(x,1,z),(.35,17,.11),GOLD)
    # Small gilded canopy over the sacred chamber, rather than a gold roof over
    # the whole building.
    cube('Golden canopy supports',(4,1,16.9),(5.4,4.5,1.0),GOLD)
    gable_roof('Golden shrine canopy',4,1,17.7,7,6,1.8,GOLD)
    cylinder('Canopy finial',(4,1,20.0),.18,1.5,GOLD,12,0.015)

    # Octagonal Paththirippuwa pavilion in the western forecourt.
    px,py=-15,-8
    cylinder('Paththirippuwa granite podium',(px,py,2.0),6.2,.9,GRANITE,8)
    cylinder('Paththirippuwa octagonal lower chamber',(px,py,5.0),5.0,5.5,WHITE,8)
    cylinder('Paththirippuwa timber balcony',(px,py,7.55),5.4,.42,TIMBER,8)
    cylinder('Paththirippuwa upper gallery',(px,py,9.5),4.3,3.6,WHITE,8)
    for i in range(8):
        a=math.tau*i/8+math.pi/8
        x=px+math.cos(a)*5.15;y=py+math.sin(a)*5.15
        cylinder('Octagonal gallery post',(x,y,7.95),.19,1.5,TIMBER,10)
        sphere('Gallery post finial',(x,y,8.85),(.3,.3,.28),GOLD,12,8)
    cylinder('Red tiled octagonal pavilion roof',(px,py,12.0),5.3,2.2,TILE,8,2.1)
    cylinder('Pavilion roof crown',(px,py,13.4),2.5,.55,TILE,8,1.4)
    cylinder('Pavilion gilded finial',(px,py,14.5),.18,1.8,GOLD,12,.02)
    # Ceremonial entrance, paired gate piers and moonstone-like semicircular step.
    for x in (-4.2,4.2):
        cube('Main gate pier',(x,-19.2,4.2),(1.4,1.2,6.2),GRANITE,.12)
        cylinder('Gate pier cap',(x,-19.2,7.55),.95,.55,WHITE,8,1.15)
    cylinder('Semicircular moonstone entrance',(0,-19.8,1.9),3.7,.35,GRANITE,24)
    # Lake edge wall with short wave-profile coping.
    for x in range(-25,26,2):
        cube('Walakulu lakefront wall',(x,-22,2.25),(1.85,.75,1.8),WHITE)
        sphere('Wave wall coping',(x,-22,3.25),(.95,.5,.38),GRANITE,12,8)
    export('kandy_maligawa')


def build_pedro_tea_factory():
    reset()
    # Sloping tea estate terraces and narrow access lane frame the factory.
    cube('Pedro tea estate yard',(0,0,.15),(74,62,.3),GARDEN)
    cube('Estate access lane',(0,-25,.32),(7,18,.24),PATH)
    for row in range(6):
        y=18-row*7.2; z=.65+row*.45
        cube('Tea terrace retaining edge',(0,y,z),(62,.36,.7),GRANITE)
        for x in range(-29,30,3):
            # closely clipped rounded bushes in curved estate rows
            xx=x+(.4 if row%2 else 0)
            sphere('Clipped tea bush',(xx,y+2.1,z+.8),(1.2,.78,.62),TEA,12,8)
            sphere('Clipped tea bush',(xx+.9,y+3.2,z+.8),(1.0,.7,.56),TEA,12,8)

    # Pedro's is a sprawling high-country factory rather than a single tower:
    # white/grey processing wings, loading floor, tall narrow windows and pitched
    # corrugated roof bays.
    cube('Factory raised loading plinth',(0,-1,1.05),(40,25,1.7),GRANITE,.18)
    cube('Main tea processing hall',(0,1,6.4),(31,20,9.2),FACTORY,.18)
    cube('West factory wing',(-17,4,5.4),(10,15,7.2),FACTORY,.12)
    cube('East drying and packing wing',(17,2,5.8),(10,19,8.0),FACTORY,.12)
    cube('Boiler room annex',(4,14,4.5),(13,8,5.4),FACTORY,.12)
    for x in (-13,-9,-5,-1,3,7,11,15):
        window('Tall factory sash window',x,-9.12,6.5,1.35,3.7,FACTORY,METAL)
        window('Upper factory sash window',x,11.12,7.2,1.2,3.0,FACTORY,METAL)
    for y in (-4,1,6):
        window('West wing high window',-22.1,y,5.8,1.25,2.6,FACTORY,METAL)
        window('East wing high window',22.1,y,6.2,1.25,2.8,FACTORY,METAL)
    # Distinct repeated pitched industrial roof bays and ridge vents.
    for x in (-13,-6.5,0,6.5,13):
        gable_roof('Corrugated factory roof bay',x,1,11.0,7.3,22,2.4,METAL)
        cube('Ridge ventilation monitor',(x,1,13.6),(.75,16,.8),METAL)
        for y in (-7,9):
            cube('Vent louvre',(x,y,13.15),(.85,.45,.28),SHADOW)
    gable_roof('West wing roof',-17,4,9.0,12,17,2.4,METAL)
    gable_roof('East wing roof',17,2,10.0,12,21,2.5,METAL)
    gable_roof('Boiler annex roof',4,14,7.2,15,10,2.0,METAL)

    # Tall masonry chimney stack with plinth, taper and pale crown band.
    cube('Chimney footing',(25,12,1.3),(5.2,5.2,2.2),GRANITE,.12)
    cylinder('Factory chimney stack',(25,12,10.2),1.75,16.0,CHIMNEY,16,1.35)
    for z in (3.0,4.2,17.2,18.3):
        cylinder('Chimney pale band',(25,12,z),1.68,.28,FACTORY,16,1.58)
    cylinder('Chimney flue rim',(25,12,18.5),1.55,.45,METAL,16,1.7)
    # Tea leaf receiving bay, loading canopy and simple factory hoist.
    cube('Covered leaf receiving dock',(0,-13,4.0),(16,6,5.4),FACTORY)
    gable_roof('Leaf bay canopy',0,-14,6.8,17,5,1.4,METAL)
    for x in (-6,6): cylinder('Dock canopy support',(x,-15,3.8),.16,4.6,METAL,10)
    cube('Loading shutter',(0,-11.15,3.8),(4.8,.2,4.0),SHADOW)
    cube('Factory hoist beam',(0,-16,10.2),(10,.6,.7),METAL)
    for x in (-4.2,4.2): cube('Factory hoist post',(x,-16,6.7),(.45,.45,7),METAL)
    # Short stone steps and retaining walls tie the main entrance to the estate path.
    for i in range(5): cube('Factory entrance step',(0,-15.5-i*.8,1.3+i*.28),(8,1.0,.28),GRANITE)
    export('tea_factory_tower')


if __name__ == '__main__':
    build_sigiriya()
    build_kandy_maligawa()
    build_pedro_tea_factory()
