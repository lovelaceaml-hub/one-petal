"""Bake the filmed cast as native armatures and corrective shapes."""
from pathlib import Path
import argparse
import numpy as np
from scipy.linalg import eigh
from .set import S, bpy, geo, arrivals, day, VIEW, light
from heart.sunrise.lens import camera
from recut.walking import shoulder, HIP, HEEL, KNEE, L_THIGH, R_THIGH
from mathutils import Matrix

DURATION = 360
FIRST = 3528
BONE = ('Pelvis','Spine','Head','Thigh.R','Calf.R','Foot.R','Upper arm.R','Forearm.R',
        'Thigh.L','Calf.L','Foot.L','Upper arm.L','Forearm.L','Bag')
SIDE = np.array([0.,0.,1.])


def decompose(r,a):
    """Separate bone motion from material deformation in rest coordinates.

    Project the measured residuals onto temporal modes. Keep a sparse
    vertex set and test the worst deviation, including the free skirt edge,
    so that the editable file stays small without sacrificing the hem.
    """
    mask = np.zeros(len(a.xyz),bool)
    for ids in (a.hanger,a.hem,a.panels,a.locks):
        if ids is not None:
            mask[ids] = True
    for ids,side,j in a.fingers:
        mask[ids] = True
    group = np.flatnonzero(mask)
    samples = []
    joints = []
    for n in range(DURATION+1):
        t = n/24.
        j = r.joints(t)
        residual = a.pose(r,t)-a.binding@j.reshape(-1,3)
        if np.max(np.abs(residual[~mask]))>.00001:
            raise ValueError('Unknown corrective shape')
        transform = (a.weights[group]@j[:,:3].reshape(-1,9)).reshape(-1,3,3).swapaxes(1,2)
        pre = np.linalg.solve(transform,residual[group,...,None])[...,0]
        samples.append(pre.ravel())
        joints.append(j)
    samples = np.array(samples,np.float64)
    _,basis = eigh(samples@samples.T)
    basis = basis[:,::-1].copy()
    for count in [8,16,24,36,48,64,80,96,130,180]:
        h = basis[:,:count]
        com = h.T@samples
        difference = (samples-h@com).reshape(DURATION+1,-1,3)
        if np.max(np.linalg.norm(difference,axis=-1))<.0011:
            return dict(modes=com.astype('f4'),poses=h.astype('f4'),
                        group=group,joints=np.asarray(joints))
    raise ValueError('Too much motion lost in fitting the shape keys')


def marks(r):
    # Use axis-aligned rest bones, without stretching the children of the
    # thigh and lower leg. This also makes editing foot contacts simpler.
    guides = [
        ([0.,0.,HIP],[0.,0.,HIP+.13],-1),
        ([0.,0.,HIP+.13],[0.,0.,1.487],0),
        ([0.,0.,1.487],[0.,0.,1.703],1)]
    for sign,k in ((1,R_THIGH),(-1,L_THIGH)):
        x = sign*.093
        shoulder_pos = shoulder(sign,r.fitted)
        guides.extend([([x,0.,HIP],[x,0.,KNEE],0),
                       ([x,0.,KNEE],[x,0.,HEEL],k),
                       ([x,0.,HEEL],[x,.181,HEEL],k+1),
                       (shoulder_pos,shoulder_pos-SIDE*.297,1),
                       (shoulder_pos-SIDE*.297,shoulder_pos-SIDE*.594,k+3)])
    side = r.style[-1]
    if side:
        x = float(shoulder(side,r.fitted)[0]+side*.007)
        guides.append(([x,0.,.812],[x,0.,.566],7 if side>0 else 12))
    return guides


def action(obj, title):
    act = bpy.data.actions.new(title)
    slot = act.slots.new(obj.id_type,obj.name)
    obj.animation_data_create()
    obj.animation_data.action = act
    obj.animation_data.action_slot = slot
    layer = act.layers.new('Picture keys')
    strip = layer.strips.new(type='KEYFRAME')
    return strip.channelbag(slot,ensure=True)


def animate(group,name,value,channel=0):
    values = np.asarray(value,'f4')
    f = group.fcurves.new(name,index=channel)
    n = len(values)
    f.keyframe_points.add(n)
    xy = np.column_stack((np.arange(n,dtype='f4')+1.,values))
    f.keyframe_points.foreach_set('co',xy.ravel())
    mode = bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items['LINEAR'].value
    f.keyframe_points.foreach_set('interpolation',np.full(n,mode,'i4'))
    f.update()


def create_armature(r,col,label,joints):
    guides = marks(r)
    bones = bpy.data.armatures.new(label+' skeleton')
    rig = bpy.data.objects.new(label+' | Rig',bones)
    col.objects.link(rig)
    rig.scale = (r.scale,)*3
    rig.show_in_front = False
    rig.data.display_type = 'STICK'
    rig.display_type = 'WIRE'
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for idx,(top,tip,parent) in enumerate(guides):
        bone = bones.edit_bones.new(BONE[idx])
        bone.head,bone.tail = top,tip
        bone.inherit_scale = 'NONE'
        if parent>=0:
            bone.parent = bones.edit_bones[BONE[parent]]
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.select_set(False)
    timeline = action(rig,label+' | Walk and greeting')
    basis = [bones.bones[name] for name in BONE[:len(guides)]]
    offsets = [a.matrix_local.copy() for a in basis]
    curves = np.zeros((len(guides),10,len(joints)),'f4')
    frames = joints.astype('f4')/r.scale
    for frame,output in enumerate(frames):
        targets = [Matrix(j.T.tolist()).to_4x4() @ rest
                   for j,rest in zip(output,offsets)]
        for k,(_,_,parent) in enumerate(guides):
            args = {} if parent<0 else dict(parent_matrix=targets[parent],
                                             parent_matrix_local=offsets[parent])
            local = basis[k].convert_local_to_pose(targets[k],offsets[k],invert=True,**args)
            offset,rot,scale = local.decompose()
            if frame and np.dot(curves[k,3:7,frame-1],rot)<0:
                rot.negate()
            curves[k,:,frame] = [*offset,*rot,*scale]
    for k,b in enumerate(basis):
        pb = rig.pose.bones[b.name]
        pb.rotation_mode = 'QUATERNION'
        for prop,start,width in [('location',0,3),('rotation_quaternion',3,4),('scale',7,3)]:
            for idx in range(width):
                v = curves[k,start+idx]
                if np.ptp(v)<.000002:
                    getattr(pb,prop)[idx] = float(v.mean())
                else:
                    animate(timeline,pb.path_from_id(prop),v,idx)
    return rig


def dress(col,label,rig,r,a,corrective,materials):
    obj = geo.mesh(bpy,label+' | Wardrobe',a.xyz,[],None,False,T=a.faces,
                   loc=(0.,0.,0.),col=col)
    me = obj.data
    obj.parent = rig
    assert len(me.vertices)==len(a.xyz) and len(me.polygons)==len(a.faces)
    for m in materials:
        me.materials.append(m)
    me.polygons.foreach_set('use_smooth',np.ones(len(a.faces),bool))
    me.polygons.foreach_set('material_index',a.materials.astype('i4'))
    attr = me.attributes.new('dye','FLOAT_COLOR','CORNER')
    col4 = np.ones((len(a.rgb),3,4),'f4')
    col4[:,:,:3] = a.rgb[:,None,:]
    attr.data.foreach_set('color',col4.ravel())
    me.color_attributes.active_color = me.color_attributes['dye']
    tex = me.attributes.new('pattern','FLOAT_VECTOR','POINT')
    tex.data.foreach_set('vector',a.xyz.ravel())
    for k in range(len(rig.data.bones)):
        vg = obj.vertex_groups.new(name=BONE[k])
        wt = a.weights[:,k]
        solid = np.flatnonzero(wt==1.)
        if len(solid):
            vg.add(solid.tolist(),1.,'REPLACE')
        for i in np.flatnonzero((wt>0.) & (wt<1.)):
            vg.add([int(i)],float(wt[i]),'REPLACE')
    mod = obj.modifiers.new('Walk','ARMATURE')
    mod.object = rig
    mod.use_deform_preserve_volume = False
    mod.use_bone_envelopes = False
    mod.use_vertex_groups = True
    obj.shape_key_add(name='Basis',from_mix=False)
    timeline = action(me.shape_keys,label+' | Cloth and loose hair')
    indices = corrective['group']
    weights = corrective['poses'].T
    for k,(delta,v) in enumerate(zip(corrective['modes'],weights)):
        key = obj.shape_key_add(name='Fold %02d'%(k+1),from_mix=False)
        key.slider_min = -1.
        gain = float(np.max(abs(v)))
        p = a.xyz.copy()
        p[indices] += delta.reshape(-1,3)*gain
        key.data.foreach_set('co',p.ravel())
        animate(timeline,key.path_from_id('value'),v/gain)
    me.update()
    rig['person'] = r.index+1
    rig['timing'] = 'Local 1 through 360. Add 3527 for the film frame.'
    return obj


def ground(mat):
    """Stick to the filmed terrain. Use the fitted walking chart at the curb."""
    from recut.walking import level, curb
    x = np.r_[np.arange(-35.,-20.,1.),np.arange(-20.,25.,.25),np.arange(25.,43.,1.)]
    d = np.arange(0.,1.0001,.0125)
    stop = np.array([curb(u) for u in x])
    a = -22.-np.ones(len(x))*4
    low = np.r_[(-38.-np.zeros((1,len(x)))),a+( -stop-.0001-a)*d[:,None]]
    high = -stop + (8.+stop)*np.linspace(0.,1.,37)[:,None]
    y = np.vstack([low,high])
    z = np.array([[level(u,v)-.0016 for u,v in zip(x,rr)] for rr in y])
    pts = np.column_stack([np.tile(x,len(y)),y.ravel(),z.ravel()])
    i = np.arange(len(pts)).reshape(y.shape)[:-1,:-1].ravel()[:,None]
    faces = i+np.array([[0,1,len(x)+1,len(x)]])
    ob = geo.mesh(bpy,'Ground | Working surface',pts,faces,mat,False,loc=(0.,0.,0.))
    ob['purpose'] = 'Height reference for the shoes. The film has its own set.'
    ob.hide_select = True
    ob.color = (.17,.18,.19,1.)


def notes(sc,credit):
    words = bpy.data.texts.new('Read me')
    words.write(f"""One Petal | Morning arrivals

Press Space to check the walk. The 360 frames here run at 24 fps.
Add 3527 to a local frame to identify the picture in the film.
The camera opens on the turn. Enable overlays to select the skeletons.
Use the individual collections to isolate a visitor. The colored surface
and simple working ground are intended for checking performance.
The final film adds the building, cars, flower and lens effects separately.

Each rig carries an action with distinct keys for both feet, chest, neck,
both arms and, when present, a bag. Each mesh carries a second action
with the changing shapes of fabric and loose hair. Retime those actions
together. These are editable approximations of the original solved meshes.

Walking performance
100STYLE Dataset by {credit}, Neutral_FW.
https://doi.org/10.5281/zenodo.8127870
CC BY 4.0 | https://creativecommons.org/licenses/by/4.0/
Upper-body movement retimed and adapted to individual steps and gestures.
MakeHuman team | head and hand bases and shape targets, CC0 1.0.
https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.md
""")
    sc['instructions'] = 'Open Read me in the Text Editor for timing and sources.'
    sc['production'] = 'Created using Blender'
    sc['source'] = f'100STYLE by {credit}. Retimed motion. CC BY 4.0. See Read me.'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='TEXT_EDITOR':
                area.spaces.active.text = words


def studio(credit):
    S.reset(2)
    S.world()
    S.camera()
    day.morning()
    light()
    sc = S.sc
    sc.name = 'One Petal | Walking study'
    sc.frame_start,sc.frame_end = 1,DURATION
    sc.render.fps = 24
    sc.render.fps_base = 1.
    sc.render.resolution_x,sc.render.resolution_y = 1920,1080
    sc.render.resolution_percentage = 100
    sc.render.image_settings.media_type = 'IMAGE'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.filepath = '//review/frame_'
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = .5
    sc.world.name = 'Morning'
    view = dict(VIEW)
    view['pos'] = np.array(view['pos'])-geo.ORG
    S.pose(view,1920,1080,None)
    cam = sc.camera
    cam.name = 'The film camera'
    win = np.array([camera((FIRST+i)/24.) for i in range(DURATION+1)])
    left,top,zoom = win.T
    animation = action(cam.data,'Follow the blossom')
    animate(animation,'lens',cam.data.lens*zoom)
    animate(animation,'shift_x',zoom*(left+.5/zoom-.5))
    animate(animation,'shift_y',-zoom*(top+.5/zoom-.5)*9./16.)
    # A neutral studio floor for reading the contact poses. Nothing from
    # the studio is added to the filmed church exposure.
    mat = bpy.data.materials.new('Studio floor')
    mat.diffuse_color = (.148,.156,.176,1.)
    mat.use_nodes = True
    node = next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    node.inputs['Base Color'].default_value = mat.diffuse_color
    node.inputs['Roughness'].default_value = .80
    ground(mat)
    notes(sc,credit)
    for name,spot in [('First greeting',57),('Returning the wave',88),
                      ('Glance back',112),('Hand lowers',135),
                      ('Side entrance',186),('Flower touches down',204)]:
        sc.timeline_markers.new(name,frame=spot)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.region_3d.view_perspective = 'CAMERA'
                space.shading.color_type = 'VERTEX'
                space.shading.light = 'STUDIO'
    return sc


def inspect(indices, testframes):
    sc = bpy.context.scene
    paths = arrivals.cast()
    maximum = 0.
    average = []
    for n in testframes:
        sc.frame_set(n)
        graph = bpy.context.evaluated_depsgraph_get()
        for i in indices:
            r,a = paths[0][i],paths[1][i]
            obj = bpy.data.objects['Visitor %02d | Wardrobe'%(i+1)].evaluated_get(graph)
            measured = np.empty_like(a.xyz)
            obj.data.vertices.foreach_get('co',measured.ravel())
            world = np.array(obj.matrix_world)
            measured = measured@world[:3,:3].T + world[:3,3]
            ref = a.pose(r,(n-1)/24.)
            err = np.linalg.norm(ref-measured,axis=1)
            if err.max()>.003:
                print('outlier',n,i,err.max(),err.mean(),err.argmax(),flush=True)
                raise ValueError('Out of tolerance')
            maximum = max(maximum,err.max())
            average.append(err.mean())
    print('Verified',len(indices),'guests',len(testframes),'instants, max error mm',
          round(float(maximum)*1000,5),'mean',round(float(np.mean(average))*1000,6),flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    parser.add_argument('--indices',type=int,nargs='+',choices=range(13),default=list(range(13)))
    parser.add_argument('--credit',help='Creator credit as printed on the linked 100STYLE record')
    parser.add_argument('--read',action='store_true')
    parser.add_argument('--every',action='store_true')
    o = parser.parse_args()
    probes = list(range(1,361)) if o.every else [1,45,80,90,112,117,133,149,183,216,257,298,360]
    if len(o.indices)!=len(set(o.indices)) or o.out.suffix.lower()!='.blend':
        parser.error('Choose distinct visitors and a Blender file')
    if o.read:
        bpy.ops.wm.open_mainfile(filepath=str(o.out),load_ui=False,use_scripts=False)
        inspect(o.indices,probes)
        return
    if o.out.exists():
        raise FileExistsError(o.out.name)
    if not o.credit:
        parser.error('Give the exact motion creator credit from the source record')
    o.out.parent.mkdir(parents=True,exist_ok=True)
    sc = studio(o.credit)
    mats = arrivals.shaders()
    routes,wardrobes = arrivals.cast()[:2]
    for i in o.indices:
        label = 'Visitor %02d'%(i+1)
        col = bpy.data.collections.new(label)
        sc.collection.children.link(col)
        r,a = routes[i],wardrobes[i]
        data = decompose(r,a)
        rig = create_armature(r,col,label,data['joints'])
        ob = dress(col,label,rig,r,a,data,mats)
        print(label,'ready',len(rig.data.bones),len(ob.data.shape_keys.key_blocks),flush=True)
        del data
    inspect(o.indices,probes)
    sc.frame_set(112)
    bpy.context.view_layer.objects.active = sc.camera
    bpy.ops.wm.save_as_mainfile(filepath=str(o.out),compress=True,relative_remap=False)
    print('saved',o.out.name,o.out.stat().st_size,flush=True)


if __name__=='__main__':
    main()
