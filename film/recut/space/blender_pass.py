"""One Petal. Bake orthographic radiance from the editable galaxy models and export actual 3D positions."""
from pathlib import Path
import argparse,sys
import numpy as np
import bpy
ap=argparse.ArgumentParser()
ap.add_argument('models',type=Path)
ap.add_argument('--output',type=Path,default=Path('stars'))
ap.add_argument('--test',action='store_true')
ap.add_argument('--stars-only',action='store_true')
ap.add_argument('--threads',type=int,default=1)
a=ap.parse_args()
out=a.output.resolve();out.mkdir(exist_ok=True)
def open_scene(src):
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),load_ui=False,use_scripts=False)
    assert not any(n.type in ('TEX_IMAGE','TEX_ENVIRONMENT') for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes)
    scene=bpy.context.scene
    scene.render.threads_mode='FIXED';scene.render.threads=a.threads
    scene.cycles.use_animated_seed=False;scene.cycles.seed=7
    scene.cycles.use_denoising=False
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.max_bounces=0
    scene.cycles.transparent_max_bounces=6
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='OPEN_EXR'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='16'
    scene.render.image_settings.exr_codec='ZIP'
    scene.camera.animation_data_clear();scene.camera.data.type='ORTHO'
    return scene
def bake(s,name,x,y,z,side,width,height=None,samples=4):
    p=out/(name+'.exr')
    if p.exists():return
    s.render.resolution_x=width;s.render.resolution_y=height or width
    s.cycles.samples=samples
    s.camera.location=(x,y,z);s.camera.data.ortho_scale=side
    s.render.filepath=str(p)
    print('Baking',name,side,'kpc at',width,flush=True)
    bpy.ops.render.render(write_still=True)
def array(obj,key):
    m=obj.data;attr=m.attributes[key];n=1 if attr.data_type=='FLOAT' else 3
    values=np.empty(len(m.vertices)*n,'f')
    attr.data.foreach_get('value' if n==1 else 'vector',values)
    return values.reshape(-1,n)
def world(obj):
    m=obj.data
    p=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',p)
    matrix=np.array(obj.matrix_world)
    return (p.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3]).astype('f')
if __name__=='__main__':
    s=open_scene(next(a.models.glob('*Original galaxies.blend')))
    print(tuple((o.name,len(o.data.vertices) if o.type=='MESH' else tuple(round(x,4) for x in o.location)) for o in s.objects),flush=True)
    print('N',[(c.name,c.hide_render) for c in bpy.data.collections],flush=True)
    if a.test:sys.exit(0)
    solar=[];disc=[]
    for obj in s.objects:
        if obj.type!='MESH' or len(obj.data.vertices)<50000:continue
        obj.hide_render=True
        if 'Luminosity' in obj.data.attributes:
            # Hidden lens particles have no evaluated world transform. Read the exact local coordinates.
            positions=np.empty(len(obj.data.vertices)*3,'f')
            obj.data.vertices.foreach_get('co',positions)
            solar.append(np.column_stack([positions.reshape(-1,3),array(obj,'Luminosity'),array(obj,'Spectrum'),array(obj,'Scale')]).astype('f'))
        else:
            disc.append(np.column_stack([world(obj),array(obj,'Light')]).astype('f'))
    solar=np.concatenate(solar)
    disc=np.concatenate(disc)
    assert len(solar)+len(disc)==1396298
    assert np.all(np.abs(solar[:,:3])<=solar[:,7,None]*.666)
    np.save(out/'solar.npy',solar);np.save(out/'disc.npy',disc)
    roots=[o for o in s.objects if o.type=='EMPTY']
    root=next(o for o in roots if o.name.startswith('01'))
    center=np.array(root.matrix_world)[:3,:3]@np.array([-8.18,0,0])
    np.save(out/'center.npy',center)
    np.save(out/'basis.npy',np.array(root.matrix_world)[:3,:3])
    print('Local origin',center,'stars',len(solar),len(disc),flush=True)
    if a.stars_only:sys.exit(0)
    bake(s,'wide',0,0,40.,38,3072,samples=4)
    # The two fast inner passes receive three additional shutter taps in the perspective lens.
    bake(s,'solar',center[0],center[1],40.,1.8,1024,samples=2)
    bake(s,'inner',center[0],center[1],40.,9,1792,samples=2)
    for root in roots:
        if root.name.startswith('01'):continue
        idx=int(root.name[1])
        for o in roots:bpy.data.collections[o.name].hide_render=(o!=root)
        bake(s,'neighbour%d'%idx,root.location[0],root.location[1],root.location[2]+40,38*max(root.scale),320,samples=4)
    s=open_scene(next(a.models.glob('*Distant galaxies.blend')))
    bake(s,'remote',0,0,40,152,1280,960,samples=3)
