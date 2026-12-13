"""Join GLB mesh objects sharing materials to reduce mobile/browser draw calls."""
import bpy, os, sys
import numpy as np

def textured(material, seed):
    if not material.use_nodes: material.use_nodes=True
    nodes=material.node_tree.nodes; links=material.node_tree.links
    shader=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not shader: return
    rng=np.random.default_rng(seed)
    noise=rng.normal(0,.035,(64,64,1))
    def image(label, rgb, noncolor=False):
        img=bpy.data.images.new(material.name+'_'+label,width=64,height=64)
        if noncolor: img.colorspace_settings.name='Non-Color'
        pixels=np.ones((64,64,4),dtype=np.float32)
        pixels[:,:,:3]=np.clip(rgb,0,1)
        img.pixels.foreach_set(pixels.ravel()); img.pack()
        tex=nodes.new('ShaderNodeTexImage'); tex.image=img
        return tex
    base=shader.inputs['Base Color']
    if not base.is_linked:
        color=np.array(material.diffuse_color[:3],dtype=np.float32)
        albedo=image('albedo',color.reshape(1,1,3)*(1+noise))
        links.new(albedo.outputs['Color'],base)
    rough=shader.inputs['Roughness']
    if not rough.is_linked:
        r=np.clip(float(rough.default_value)+noise*.7,0,1)
        roughmap=image('roughness',np.repeat(r,3,axis=2),True)
        links.new(roughmap.outputs['Color'],rough)
    normal=shader.inputs['Normal']
    if not normal.is_linked:
        rgb=np.concatenate((.5+noise*.65,.5+np.roll(noise,1,axis=0)*.65,np.ones_like(noise)),axis=2)
        ntex=image('normal',rgb,True)
        nmap=nodes.new('ShaderNodeNormalMap'); nmap.inputs['Strength'].default_value=.22
        links.new(ntex.outputs['Color'],nmap.inputs['Color']); links.new(nmap.outputs['Normal'],normal)

def optimize(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    for i,material in enumerate(bpy.data.materials): textured(material,i+17)
    buckets={}
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH': continue
        key=tuple(sorted(id(slot.material) for slot in obj.material_slots if slot.material))
        if not key: continue
        buckets.setdefault(key,[]).append(obj)
    before=sum(len(v) for v in buckets.values())
    for objects in buckets.values():
        if len(objects)<2: continue
        bpy.ops.object.select_all(action='DESELECT')
        for obj in objects: obj.select_set(True)
        bpy.context.view_layer.objects.active=objects[0]
        bpy.ops.object.join()
    after=sum(1 for obj in bpy.context.scene.objects if obj.type=='MESH')
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',export_apply=True)
    print(os.path.basename(path),before,'mesh parts ->',after)

for path in sys.argv[sys.argv.index('--')+1:]: optimize(os.path.abspath(path))
