"""Build an editable dusk Liberty Island insert and evaluate it for the harbor.

Use a Python interpreter with Blender's bpy module, NumPy, Shapely and SciPy.
Run with the repository's film folder on PYTHONPATH and ONE_PETAL_WORK set.
"""
import argparse
import os
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
import numpy as np
from heart.liberty.check import check
from heart.west.harbor import lens
from heart.measures import axes
from heart.journey.liberty import monument, island

ROOT=Path(os.environ['ONE_PETAL_WORK'])
HERE=Path(__file__).resolve().parent
BASE=Matrix.Translation((0.,0.,49.96)) @ Matrix.Rotation(np.radians(33.05),4,'Z')
PALETTE=[
    ('Weathered copper',(77,145,126),.61,.24),
    ('Gold leaf',(250,172,59),.31,.93),
    ('Warm granite',(168,139,117),.81,.01),
    ('Coping',(179,165,141),.77,.03),
    ('Fort walls',(123,102,94),.82,.03),
    ('Ironwork',(67,71,70),.47,.57),
    ('Lit glazing',(55,69,62),.32,.32),
    ('Pale paving',(144,145,147),.77,.04),
    ('Bronze edges',(52,110,103),.48,.51)]
GESTURE=['Figure and torch','Stonework and glazing','Island and landing','Light and camera']
CREDITS='''Liberty Island | One Petal

The animated lens follows the film frame numbers. Select frame 1462 to judge
the close pass, frame 1416 for island context. World metres, Z up, east X.
Camera and lighting live in the last collection. The water and world in this
file are preview aids. Film geometry and light data are exported with build.py
and integrated in the Journey harbor renderer. For material tuning see
liberty.hpp and HANDOFF.md in film/heart/journey/liberty.

This asset adapts the Statue Of Liberty Bronze Model (CC BY 4.0).
https://sketchfab.com/3d-models/statue-of-liberty-bronze-model-5b9aa58d51624f01b9009b52379bf18a
https://creativecommons.org/licenses/by/4.0/
https://huggingface.co/datasets/allenai/objaverse
Creator credit and provenance accompany the film in the West source notes.
The figure is rescaled and reshaped with a replacement crown band, inscription,
folds, torch, gallery and weathering. Lower stairways and Fort Wood are adapted
from the ImmersiveMap Statue of Liberty asset (CC0).
https://immersivemap.dev/models/9644/12322/statue-of-liberty/
The original lower site geometry was realigned. The pedestal, landscaping,
landings and lighting have been rebuilt. Map outline © OpenStreetMap
contributors, ODbL. See film/heart/harbor/README.md for site data credits.
'''


def attribute(mesh,key,data,domain='POINT',kind='INT'):
    attr=mesh.attributes.new(key,kind,domain)
    name,typ=('value','i4') if kind=='INT' else ('vector','f4') if kind=='FLOAT_VECTOR' else ('value','f4')
    attr.data.foreach_set(name,np.ascontiguousarray(data,dtype=typ).ravel())


def read(mesh,key,dim=1):
    attr=mesh.attributes[key]
    prop='vector' if dim==3 else 'value'
    values=np.empty((len(attr.data),dim),'i4' if attr.data_type=='INT' else 'f4')
    attr.data.foreach_get(prop,values.ravel())
    return values if dim==3 else values.ravel()


def rgb8(color):
    return (*np.square(np.asarray(color)/255.).tolist(),1.)


def material(name,color,rough,metal,kind):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=rgb8(color)
    if not mat.use_nodes:
        mat.use_nodes=True
    tree=mat.node_tree
    b=tree.nodes.get('Principled BSDF')
    b.inputs['Metallic'].default_value=metal
    b.inputs['Roughness'].default_value=rough
    b.inputs['Base Color'].default_value=rgb8(color)
    def node(t,name,x,y):
        a=tree.nodes.new(t)
        a.label=name
        a.location=(x,y)
        return a
    if kind in (1,6):
        b.inputs['Emission Color'].default_value=rgb8([255,186,77] if kind==1 else [255,183,89])
        b.inputs['Emission Strength'].default_value=2.63 if kind==1 else 1.09
    if kind==9:
        tint=node('ShaderNodeAttribute','Island paint',-430,120)
        tint.attribute_name='Surface paint'
        tree.links.new(tint.outputs['Color'],b.inputs['Base Color'])
        power=node('ShaderNodeAttribute','Lamp power',-460,-140)
        power.attribute_name='Preview light'
        tree.links.new(power.outputs['Fac'],b.inputs['Emission Strength'])
        tree.links.new(tint.outputs['Color'],b.inputs['Emission Color'])
    elif kind in (0,1,2,3,4,7,8):
        coord=node('ShaderNodeTexCoord','Locked to local metres',-1050,60)
        scale=node('ShaderNodeVectorMath','Rain flow',-860,60)
        scale.operation='MULTIPLY'
        scale.inputs[1].default_value=(3.7,3.7,.93) if kind==0 else (2.,2.,2.)
        tree.links.new(coord.outputs['Object'],scale.inputs[0])
        noise=node('ShaderNodeTexNoise','Oxide and pores',-654,70)
        noise.inputs['Scale'].default_value=1.26 if kind!=1 else 5.61
        noise.inputs['Detail'].default_value=5.33
        noise.inputs['Roughness'].default_value=.58
        tree.links.new(scale.outputs[0],noise.inputs['Vector'])
        ramp=node('ShaderNodeValToRGB','Matte highlights',-414,236)
        left,right=ramp.color_ramp.elements
        left.position,right.position=.19,.87
        low,high=np.asarray(color)*.72,np.minimum(np.asarray(color)*1.32,255.)
        if kind==0:
            low,high=[39,87,84],[161,181,124]
            ramp.color_ramp.elements.new(.55).color=rgb8([72,147,127])
        left.color,right.color=rgb8(low),rgb8(high)
        tree.links.new(noise.outputs['Fac'],ramp.inputs['Fac'])
        tree.links.new(ramp.outputs[0],b.inputs['Base Color'])
        bump=node('ShaderNodeBump','Hammer marks' if kind in (0,1) else 'Grain',-334,-113)
        bump.inputs['Strength'].default_value=.15 if kind in (0,1) else .27
        bump.inputs['Distance'].default_value=.018 if kind in (0,1) else .04
        tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'],b.inputs['Normal'])
    return mat


def surface(name,data,collection,materials,key):
    mesh=bpy.data.meshes.new(name)
    v,f=data['v'],data['f']
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set('co',np.ascontiguousarray(v,'f4').ravel())
    mesh.loops.add(f.size)
    mesh.loops.foreach_set('vertex_index',np.ascontiguousarray(f,'i4').ravel())
    mesh.polygons.add(len(f))
    mesh.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i4'))
    mesh.update(calc_edges=True)
    for mat in materials:
        mesh.materials.append(mat)
    if key==0:
        mesh.polygons.foreach_set('material_index',np.ascontiguousarray(data['m'],'i4'))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(f),'?'))
        attribute(mesh,'Reference normal',data['n'],kind='FLOAT_VECTOR')
        attribute(mesh,'Weathering',data['tint'],kind='FLOAT_VECTOR')
        attribute(mesh,'Sky visibility',data['ao'])
        attribute(mesh,'Floodlights',data['lamp'])
    else:
        for label,field in [('Family','m'),('Stability','id'),('Power','glow')]:
            attribute(mesh,label,data[field],'FACE')
        attribute(mesh,'Linear paint bytes',data['rgb'],'FACE','FLOAT_VECTOR')
        attribute(mesh,'Local UV',np.c_[data['uv'],np.zeros(len(v),'f4')],kind='FLOAT_VECTOR')
        power=np.where(data['m']>=11,data['glow']/88.,0.)
        attribute(mesh,'Preview light',power,'FACE','FLOAT')
        brush=mesh.color_attributes.new(name='Surface paint',type='BYTE_COLOR',domain='CORNER')
        color=np.repeat(data['rgb'],3,axis=0).astype('f4')/255.
        brush.data.foreach_set('color_srgb',np.column_stack([color,np.ones(len(color),'f4')]).ravel())
        mesh.color_attributes.active_color=brush
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    obj['Harbor key']=key
    if key==0:
        obj.matrix_world=BASE
        obj['Lamp note']='Vertex attributes store the prior bake and staged soft fill for new stone details.'
    return obj


def filigree(collection,mats):
    """Build small details with native editable Blender curves.

    Keep curves in the editable asset. Evaluate the swept profile just once
    in Blender when exporting to the shared ray scene.
    """
    def make(name,width,index,light):
        curve=bpy.data.curves.new(name,'CURVE')
        curve.dimensions='3D'
        curve.resolution_u=4
        curve.bevel_depth=width
        curve.bevel_resolution=1
        curve.use_fill_caps=True
        curve.materials.append(mats[index])
        obj=bpy.data.objects.new(name,curve)
        collection.objects.link(obj)
        obj.matrix_world=BASE
        obj['Harbor key']=0
        obj['Family']=index
        obj['Lamp']=light
        return curve
    def line(curve,points,closed=False):
        xyz=np.asarray(points,'f4').reshape(-1,3)
        s=curve.splines.new('POLY')
        s.points.add(len(xyz)-1)
        s.points.foreach_set('co',np.column_stack([xyz,np.ones(len(xyz),'f4')]).ravel())
        s.use_cyclic_u=closed
    # Broken chain in the small gap between the hem and the edge of the plinth.
    loops=make('Broken links at the forward foot',.069,8,128)
    t=np.arange(24)*np.pi/12
    for i in range(6):
        rx=.275*np.cos(t)
        ry=.156*np.sin(t)
        a,b=np.cos(.38+i*.1),np.sin(.38+i*.1)
        line(loops,np.c_[1.42+i*.43+rx*a-ry*b,-5.52+.071*i+rx*b+.84*ry*a,
                          .241+.04*np.sin(i*1.4)+ry*(.41 if i%2 else -.63)],True)
    # Raised frame along the two exposed tablet edges.
    edge=make('Tablet cover and edge bead',.041,0,116)
    p=np.array([8.71679,-.68377,23.80755])
    dx=np.array([.664443,-.628230,-.404774])
    dy=np.array([.526902,.009695,.849871])
    n=np.array([-.529990,-.777967,.337457])
    line(edge,np.array([p-1.76*dx-3.0*dy,p-1.76*dx+.041*dy,
                        p+1.50*dx+.041*dy,p+1.50*dx-2.73*dy])+n*.017)
    # A returned inner cross rail below the top lip of the torch balcony.
    rim=make('Returned rail below the torch cup',.019,8,129)
    t=np.arange(72)*np.pi/36
    for height,radius in ((43.38,1.491),(43.704,1.441)):
        line(rim,np.c_[-3.46+radius*np.cos(t),-6.31+radius*np.sin(t),height+t*0],True)
    # Continuous metal rails above the parapet.
    upper=make('Handrail above the five front panels',.036,5,81)
    for j in range(4):
        x=np.linspace(-8.14,8.14,6)
        base=np.array([[-8.04,-8.12,-3.39],[8.04,-8.12,-3.39]])
        ang=j*np.pi/2
        rot=np.array([[np.cos(ang),np.sin(ang),0],[-np.sin(ang),np.cos(ang),0],[0,0,1]])
        line(upper,base@rot)
        for col in x:
            line(upper,np.array([[col,-8.12,-3.84],[col,-8.12,-3.38]])@rot)


def preview(scene,collection):
    cam=bpy.data.cameras.new('West approach lens')
    cam.sensor_width=36
    cam.sensor_fit='HORIZONTAL'
    cam.clip_start,cam.clip_end=.07,28000
    ob=bpy.data.objects.new('Atlantic to Harbor | 24 fps',cam)
    collection.objects.link(ob)
    scene.camera=ob
    ob.rotation_mode='QUATERNION'
    prev=None
    for i in range(scene.frame_start,scene.frame_end+1):
        x,y,z,a,b,c,f=lens(i/24.)
        ob.location=(x,y,z)
        q=Matrix(axes(a,b,c).T.tolist()).to_quaternion()
        if prev is not None and q.dot(prev)<0:
            q.negate()
        ob.rotation_quaternion=q
        prev=q
        cam.lens=18/np.tan(np.deg2rad(f*.5))
        ob.keyframe_insert(data_path='location',frame=i)
        ob.keyframe_insert(data_path='rotation_quaternion',frame=i)
        cam.keyframe_insert(data_path='lens',frame=i)
    scene.frame_set(1462)
    for f,name in [(1390,'Harbor'),(1416,'Eleven points'),(1462,'Orchestral return'),(1486,'Pass')]:
        scene.timeline_markers.new(name,frame=f)
    world=bpy.data.worlds.new('Amber horizon and violet vault')
    scene.world=world
    if not world.use_nodes:
        world.use_nodes=True
    tree=world.node_tree
    coord=tree.nodes.new('ShaderNodeTexCoord')
    coord.location=(-922,65)
    split=tree.nodes.new('ShaderNodeSeparateXYZ')
    split.location=(-715,65)
    levels=tree.nodes.new('ShaderNodeMapRange')
    levels.location=(-511,65)
    levels.inputs[1].default_value=-.38
    levels.inputs[2].default_value=.006
    tree.links.new(coord.outputs['Normal'],split.inputs[0])
    tree.links.new(split.outputs['Z'],levels.inputs[0])
    ramp=tree.nodes.new('ShaderNodeValToRGB')
    ramp.location=(-296,65)
    ramp.color_ramp.elements[0].color=rgb8([60,62,128])
    ramp.color_ramp.elements[1].color=rgb8([250,144,105])
    ramp.color_ramp.elements.new(.62).color=rgb8([177,96,153])
    tree.links.new(levels.outputs[0],ramp.inputs['Fac'])
    tree.links.new(ramp.outputs[0],tree.nodes.get('Background').inputs['Color'])
    # Explicit review lighting, independent of the hero mesh's fixed transport.
    for name,p,target,color,energy,size in [
        ('West rim',(-83,14,86),(1,0,69),(1.,.48,.19),63000,17),
        ('Copper key',(-29,-35,54),(1,-2,69),(1.,.87,.69),69000,19),
        ('Sky return',(53,-24,84),(1,-2,69),(.34,.57,1.),42000,26),
        ('Lamp under flame',(-.02,-9.,92.),(-.01,-6.6,94.),(1.,.66,.21),1250,1.4),
        ('Granite wash',(7,-32,19),(3,-4,28),(1.,.71,.32),2650,7)]:
        source=bpy.data.lights.new(name,'AREA')
        source.energy=energy
        source.size=size
        source.color=color
        lamp=bpy.data.objects.new(name,source)
        collection.objects.link(lamp)
        lamp.location=p
        lamp.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    # No ocean mesh is included in the export. Production water is the shared
    # animated, reflecting surface, integrated in the harbor renderer.
    sea=bpy.data.meshes.new('Preview harbor surface')
    sea.from_pydata([(-8200,-8200,0),(8200,-8200,0),(8200,8200,0),(-8200,8200,0)],[],[(0,1,2,3)])
    coat=material('Preview water',(59,79,113),.17,.42,10)
    tree=coat.node_tree
    texture=tree.nodes.new('ShaderNodeTexNoise')
    texture.location=(-610,-70)
    texture.inputs['Scale'].default_value=1.42
    coordinate=tree.nodes.new('ShaderNodeTexCoord')
    coordinate.location=(-886,-70)
    tree.links.new(coordinate.outputs['Object'],texture.inputs['Vector'])
    bump=tree.nodes.new('ShaderNodeBump')
    bump.location=(-354,-70)
    bump.inputs['Strength'].default_value=.23
    bump.inputs['Distance'].default_value=.067
    tree.links.new(texture.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'],tree.nodes.get('Principled BSDF').inputs['Normal'])
    sea.materials.append(coat)
    collection.objects.link(bpy.data.objects.new('Preview water only',sea))


def create(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name='Liberty | Dusk approach'
    scene.render.engine='CYCLES'
    scene.cycles.samples=32
    scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED'
    scene.render.threads=1
    scene.render.resolution_x,scene.render.resolution_y=1920,1080
    scene.render.resolution_percentage=100
    scene.render.fps=24
    scene.frame_start,scene.frame_end=1296,1512
    scene.unit_settings.system='METRIC'
    scene['Film']='One Petal | Journey | Dusk study'
    scene['Production']='Export the evaluated geometry to the shared harbor renderer. Read HANDOFF.md.'
    scene['Credits']='Adapted bronze under CC BY 4.0. Read Credits and use inside this file.'
    bpy.data.texts.new('Credits and use').write(CREDITS)
    groups=[]
    for i,label in enumerate(GESTURE):
        g=bpy.data.collections.new(f'{i+1:02} | {label}')
        groups.append(g)
        scene.collection.children.link(g)
    mats=[material(*m,k) for k,m in enumerate(PALETTE)]
    palette=material('Island palette',(143,138,110),.75,.03,9)
    for name,data in monument.build(source/'liberty/liberty.npz').items():
        key=1 if 'stone' in name.lower() or 'gallery piers' in name.lower() or 'granite' in name.lower() or 'fort wood' in name.lower() else 0
        surface(name,data,groups[key],mats,0)
    filigree(groups[0],mats)
    for name,data in island.build(source/'ny/island.npy').items():
        surface(name,data,groups[2],[palette],2)
    preview(scene,groups[3])
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            s=area.spaces.active
            s.clip_end=28000.
            s.shading.color_type='MATERIAL'
            s.region_3d.view_perspective='CAMERA'
    bpy.context.view_layer.update()


def evaluated(obj,graph):
    ob=obj.evaluated_get(graph)
    mesh=ob.to_mesh(preserve_all_data_layers=True,depsgraph=graph)
    try:
        mesh.calc_loop_triangles()
        v=np.empty((len(mesh.vertices),3),'f4')
        mesh.vertices.foreach_get('co',v.ravel())
        key=obj['Harbor key']
        transform=ob.matrix_world
        if key==0:
            transform=BASE.inverted()@transform
        w=np.asarray(transform,dtype='f4')
        if not np.allclose(w,np.eye(4),atol=.00001):
            v=v@w[:3,:3].T+w[:3,3]
        f=np.empty((len(mesh.loop_triangles),3),'i4')
        p=np.empty(len(f),'i4')
        mesh.loop_triangles.foreach_get('vertices',f.ravel())
        mesh.loop_triangles.foreach_get('polygon_index',p)
        a,b,c=v[f].transpose(1,0,2)
        ng=np.cross(b-a,c-a)
        good=np.linalg.norm(ng,axis=1)>1.e-7
        f,p,ng=f[good],p[good],ng[good]
        if key==2:
            return dict(v=v,f=f,n=monument.normal(ng).astype('f4'),
                        m=read(mesh,'Family')[p].astype('u1'),
                        id=read(mesh,'Stability')[p].astype('u2'),
                        glow=read(mesh,'Power')[p].astype('u1'),
                        uv=read(mesh,'Local UV',3)[:,:2],
                        rgb=read(mesh,'Linear paint bytes',3)[p].astype('u1'))
        if obj.type=='CURVE':
            part=monument.Sculpture()
            part.part(v,f,int(obj['Family']))
            return monument.paint(part,sky=187,light=float(obj['Lamp']))
        labels=np.empty(len(mesh.polygons),'i4')
        mesh.polygons.foreach_get('material_index',labels)
        n=read(mesh,'Reference normal',3)
        if not np.allclose(w,np.eye(4),atol=.00001):
            n=monument.normal(n@np.linalg.inv(w[:3,:3])).astype('f4')
        data=dict(v=v,f=f,n=n,m=labels[p].astype('u1'),ao=read(mesh,'Sky visibility').astype('u1'),
                  lamp=read(mesh,'Floodlights').astype('u1'),
                  tint=read(mesh,'Weathering',3).astype('u1'))
        if len(f)!=len(good):
            data=monument.subset(data,np.ones(len(f),dtype=bool))
        return data
    finally:
        ob.to_mesh_clear()


def export(out):
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    sets={0:[],2:[]}
    for obj in bpy.context.scene.objects:
        if obj.hide_render or 'Harbor key' not in obj:
            continue
        mesh=evaluated(obj,graph)
        sets[obj['Harbor key']].append(mesh)
        print(obj.name, len(mesh['v']),len(mesh['f']),flush=True)
    statue=monument.join(sets[0])
    shore=island.join(sets[2])
    data={'journey':statue,'garden':shore}
    for name in data:
        np.savez_compressed(out/(name+'.partial.npz'),**data[name])
    check(out/'journey.partial.npz')
    assert shore['f'].min()==0 and shore['f'].max()==len(shore['v'])-1
    assert np.isfinite(shore['v']).all() and np.isfinite(shore['uv']).all()
    assert np.allclose(np.linalg.norm(shore['n'],axis=-1),1.,atol=1.e-4)
    print('Island',len(shore['v']),len(shore['f']),flush=True)
    for name in data:
        (out/(name+'.partial.npz')).replace(out/(name+'.npz'))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--source',type=Path,default=ROOT)
    cli.add_argument('--out',type=Path,default=ROOT/'liberty')
    cli.add_argument('--export',type=Path,help='Re-export an edited Blender file')
    args=cli.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    if args.export:
        bpy.ops.wm.open_mainfile(filepath=str(args.export),load_ui=False,use_scripts=False)
    else:
        create(args.source)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'Liberty.blend'),compress=True)
    export(args.out)
