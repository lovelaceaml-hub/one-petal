"""Blender set extension, survey-metre camera and evaluated triangle export.

Run as a script in Blender. No map imagery is loaded. The original measured
building walls are a switchable context model in the .blend. Only objects
marked with 'journey_surface' are added to the ray tracer.
"""
from pathlib import Path
from math import pi, sin, cos, sqrt
import sys
import random
from collections import defaultdict

import bpy
import numpy as np
from mathutils import Matrix, Vector

SCENE = bpy.context.scene
SLOTS = {
    # Material kind, linear RGB in the practical light rig
    'Ochre stone': (30, (.58, .292, .115)),
    'Veined limestone': (30, (.85, .673, .492)),
    'Ironwork': (30, (.072, .054, .048)),
    'Bronze': (30, (.35, .153, .043)),
    'Slates': (30, (.049, .074, .125)),
    'Amber lantern': (31, (3.82, 1.55, .31)),
    'Marquee bulbs': (31, (3.5, 2.69, 1.54)),
    'Warm shade': (31, (1.67, .63, .135)),
    'Opal glazing': (32, (.185, .21, .258)),
    'Crimson canvas': (33, (.86, .045, .026)),
    'Cafe linen': (33, (.91, .732, .386)),
    'Periwinkle': (34, (.11, .35, 1.39)),
    'Opera rose': (34, (1.58, .045, .408)),
    'Lamp glass': (35, (5.6, 3.47, 1.66)),
}
R = random.Random(74089)
MATERIALS = {}
SECTIONS = defaultdict(lambda: [[], []])
STONE = 'Veined limestone'
DARK = 'Ironwork'
GOLD = 'Amber lantern'
RAIL = 'Bronze'
GLASS = 'Opal glazing'
BULB = 'Lamp glass'
GROUP = None


def section(label):
    global GROUP
    GROUP = bpy.data.collections.new(label)
    SCENE.collection.children.link(GROUP)


def poly(name, vertices, faces):
    coords, polys = SECTIONS[name]
    i = len(coords)
    coords.extend(vertices)
    polys.extend([tuple(v + i for v in f) for f in faces])


def box(name, center, dim):
    x, y, z = center
    a, b, c = (m / 2 for m in dim)
    pts = [(x + a * i, y + b * j, z + c * k)
           for k in [-1, 1] for i, j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    poly(name, pts, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])


def rod(name, a, b, r, count=6, taper=1.):
    a, b = Vector(a), Vector(b)
    axis = (b-a).normalized()
    side = axis.orthogonal().normalized()
    cross = axis.cross(side)
    points = [pos+(side*cos(i*2*pi/count)+cross*sin(i*2*pi/count))*radius
              for pos, radius in [(a,r),(b,r*taper)] for i in range(count)]
    poly(name, points, [(i,(i+1)%count,count+(i+1)%count,count+i) for i in range(count)]
         + [tuple(reversed(range(count))),tuple(range(count,count*2))])


def string(a, b, count, depth, bulb=.075):
    a, b = Vector(a), Vector(b)
    last = a
    for i in range(1, count+1):
        f = i/count
        p = a.lerp(b, f) - Vector((0, 0, 4*depth*f*(1-f)))
        rod(DARK, last, p, .016, 4)
        if i != count:
            rod(DARK, p, p-Vector((0,0,.115)), .029, 4)
            rod(BULB, p-Vector((0,0,.115)), p-Vector((0,0,.27)), bulb, 5, 1.15)
        last = p


def finish():
    for name, (verts, faces) in SECTIONS.items():
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        GROUP.objects.link(obj)
        obj['journey_surface'] = True
        mesh.materials.append(MATERIALS[name])
    SECTIONS.clear()


def terrace():
    # Two café levels over the southern glazed arcade. Work in metres
    # relative to the city origin. Leave the foot of the iron lattice clear.
    section('01 | Elevated terrace and strings')
    x, y, z = 66.95, -44., 7.57
    box('Ochre stone', (x,y,z-.42),(9.84,39.,.82))
    box('Warm shade', (x-.16,y,z-.71),(9.96,39.28,.29))
    box(DARK, (x,y,z+.01),(9.92,39.,.13))
    for n in range(61):
        box(RAIL,(x-4.92,y+19.-n*.63,z+.59),(.059,.058,1.18))
    for h, col, w in [(1.15,STONE,.116),(.34,RAIL,.138),(.05,GOLD,.133)]:
        box(col,(x-4.94,y,z+h),(w,39.14,w))
        for end in [-1,1]:
            box(col,(x,y+end*19.49,z+h),(9.91,w,w))
    # A projecting steel pergola, strands of festoon lights and table lamps.
    for row in range(9):
        cy=y-19.25+row*4.81
        for dx in [-4.38,4.31]:
            box(STONE,(x+dx,cy,z+1.94),(.206,.22,3.84))
            box(RAIL,(x+dx,cy,z+.38),(.29,.34,.77))
            box('Marquee bulbs',(x+dx,cy,z+3.69),(.243,.275,.16))
        box(STONE,(x,cy,z+3.9),(9.42,.18,.294))
        string((x-4.4,cy+.27,z+3.84),(x+4.42,cy+.27,z+3.84),12,.53)
        if row==8:
            break
        for dx in [-3.47,.04,3.39]:
            for j in [-1,1]:
                cx=x+dx+R.uniform(-.16,.16)
                cy0=cy+2.39+j*1.03
                rod(DARK,(cx,cy0,z+.11),(cx,cy0,z+.95),.069)
                rod('Cafe linen',(cx,cy0,z+.92),(cx,cy0,z+.997),.45,9)
                rod(BULB,(cx,cy0,z+1.),(cx,cy0,z+1.22),.106)
                for d in [-1,1]:
                    boat=cx+d*R.uniform(.62,.78)
                    box(RAIL,(boat,cy0,z+.37),(.23,.24,.59))
                    box('Crimson canvas',(boat,cy0,z+.56),(.42,.45,.14))
                    box('Crimson canvas',(boat+d*.18,cy0,z+.81),(.084,.436,.44))
    for dx in [-4.39,0,4.39]:
        box(STONE,(x+dx,y,z+4.01),(.22,39.34,.21))
        box('Warm shade',(x+dx,y,z+3.89),(.09,39.1,.13))
    for y0 in [-61.,-51.41,-32.22]:
        for t in [-1,1]:
            p=x+1.7*t
            rod(DARK,(p,y0,z+.22),(p,y0,z+3.6),.051)
            for j in range(8):
                u=j*pi/4
                edge=[(p+1.61*cos(a),y0+1.61*sin(a),z+2.88) for a in (u,u+pi/4)]
                poly('Crimson canvas' if j%2 else 'Cafe linen',
                     [*edge,(p,y0,z+3.5)],[(0,1,2)])
    finish()

    section('02 | Brass details and awnings')
    for cy, w in [(31.1,17.6),(-8.1,17.7)]:
        x=62.77 if cy<0 else 65.38
        for j in range(18):
            y=cy+w*(j/18-.5)
            poly('Crimson canvas', [(x,y,2.6),(x+4.91,y,4.13),(x+4.91,y+w/18,4.13),
                                   (x,y+w/18,2.6),(x,y,2.14),(x,y+w/18,2.14)],
                 [(0,1,2,3),(0,3,5,4)])
            rod('Marquee bulbs',(x-.01,y,1.89),(x-.01,y,2.12),.121)
            if j%3==0:
                rod(RAIL,(x,y,-2.88),(x,y,2.18),.093)
        box(GOLD,(x,cy,2.16),(.107,w,.108))
    # Alternating light and shade on the pool surround and the front arcade.
    for i in range(38):
        phi=2*pi*i/38
        r=25.1+R.uniform(-.24,.33)
        x=171.4+r*cos(phi)
        y=-6.7+r*sin(phi)
        rod(DARK,(x,y,7.84),(x,y,8.36),.072)
        rod('Warm shade',(x,y,8.33),(x,y,8.56),.144)
    finish()


def tower():
    # Keep the perforated structure of the existing tower. Add recessed
    # restaurant reveals inside its cantilever, a lit underside and head rail.
    section('03 | Tower loggia')
    for k in range(4):
        phi=pi/4+k*pi/2
        def t(x,y,z):
            return (110+x*cos(phi)-y*sin(phi),-8+x*sin(phi)+y*cos(phi),z-3.18)
        for z,r,depth,tint in [(30.21,.127,19.51,GOLD),(30.48,.092,19.59,STONE),
                               (30.91,.09,19.61,'Marquee bulbs'),(35.73,.12,19.58,RAIL)]:
            rod(tint,t(-depth,depth,z),t(depth,depth,z),r,6)
        for j in range(-11,12):
            p=j*1.684
            rod(RAIL,t(p,19.62,30.39),t(p,19.62,31.35),.067,6,.85)
            rod(BULB,t(p,19.61,30.07),t(p,19.61,30.26),.084)
            rod(DARK,t(p,16.34,26.96),t(p,19.69,30.43),.144)
    finish()


def corner():
    # Folding window wall and slab returns along the setback behind the
    # four pedestrian decks. The survey mass steps at the end core.
    section('04 | North wing in the intersection')
    for j in range(25):
        z=7.+j*2.67
        box('Ochre stone',(191.3,338.78,z),(81.95,1.08,.34))
        box('Opera rose',(191.3,338.15,z+.15),(81.96,.18,.088))
        for k in range(26):
            x=152.1+3.128*k
            box(GLASS,(x,338.94,z+1.44),(3.055,.35,2.397))
            box(STONE,(x-1.58,338.25,z+1.36),(.154,.41,2.57))
    for x in (151.66,232.27):
        box(STONE,(x,338.21,40.35),(1.66,1.17,66.4))
        box('Periwinkle',(x,337.57,40.39),(.169,.218,66.47))
    for x in [132.,156.,181.,205.]:
        box('Ochre stone',(x,87.69,41.2),(1.04,.65,65.94))
        box('Warm shade',(x-.27,87.3,41.2),(.19,.147,65.87))
    for row in range(20):
        z=11.+row*3.13
        box(RAIL,(151.5,87.41,z),(62.23,.57,.171))
    finish()

    section('05 | Market arcades')
    for x0,y0,length in [(77.,193.8,34.),(88.,154.1,26.),(66.,101.,20.1),(74.,82.,10.)]:
        for side in [-1,1]:
            cy=y0+.5*length*side
            box('Ochre stone',(x0+6.7,cy,1.72),(14.,.89,10.19))
            for h in (1.,4.,6.6):
                box('Periwinkle',(x0+6.7,cy+side*.48,h),(14.2,.17,.22))
        count=round(length/3.32)
        for i in range(count):
            cy=y0+length*((i+.5)/count-.5)
            w=length/count
            box(GLASS,(x0-.82,cy,1.6),(.22,w-.17,8.48))
            box(DARK,(x0-1.,cy-.5*w,1.6),(.21,.155,8.97))
            for z in (1.35,5.65):
                box('Opera rose' if i%3 else 'Periwinkle',(x0-1.69,cy,z),(1.8,w-.18,.24))
                box('Marquee bulbs',(x0-2.46,cy,z-.27),(.13,w-.24,.16))
                rod(RAIL,(x0-2.52,cy-.5*w,-3.6),(x0-2.52,cy-.5*w,z),.081)
            for j in range(3):
                y=cy+(j-1)*.74
                rod(BULB,(x0-2.5,y,4.31),(x0-2.5,y,4.88),.126)
        for z in (6.61,6.97):
            box('Periwinkle',(x0-2.42,y0,z),(.19,length+.45,.136))
    finish()


def crossings():
    # Decks are already surveyed. The support and escalator landings are
    # inset from the lanes. Curb distances are relative to the same origin.
    section('06 | Crossing landings and kerbs')
    for x,y,z,phi in [(-3.5,190.,3.13,0.),(57.,190.,3.13,pi),
                      (-36.8,217.,3.37,pi/2),(-36.8,262.,3.37,-pi/2),
                      (101.6,226.2,2.02,pi/2),(102.4,257.,2.02,-pi/2)]:
        def pt(a,b,h):
            return x+a*cos(phi)-b*sin(phi),y+a*sin(phi)+b*cos(phi),z+h
        for side in (-1,1):
            rod('Ochre stone',pt(.8,side*2.36,-8.3),pt(.8,side*2.36,-.56),.574,9,1.12)
            rod(STONE,pt(.8,side*2.36,-1.29),pt(.8,side*2.36,-.79),.72,8,1.42)
            for i in range(4):
                rod(RAIL,pt(.17+i*1.69,side*2.96,.17),pt(.17+i*1.69,side*2.96,2.41),.049)
            rod('Marquee bulbs',pt(0,side*2.96,2.36),pt(5.92,side*2.96,2.36),.058)
        for i in range(6):
            poly('Slates',[pt(0,i-3,2.46),pt(6,i-3,2.46),pt(6,i-2,2.46),pt(0,i-2,2.46)],[(0,1,2,3)])
            rod(STONE,pt(.14,i-3,2.41),pt(5.94,i-3,2.41),.114)
    # Drop-off lay-by. Metal necks, two bands and small practicals.
    for n in range(25):
        x=62.8+n*1.25
        y=-86.7-.12*n
        g=-3.68+.042*n
        rod(RAIL,(x,y,g),(x,y,g+1.07),.087)
        rod('Warm shade',(x,y,g+.82),(x,y,g+.92),.092)
        rod(STONE,(x,y,g+.96),(x,y,g+1.08),.103,6,.68)
    for k in range(14):
        y=-92.9-k*1.39
        z=-3.39-.013*k
        box(STONE,(63.08,y,z),(4.84,.62,.084))
    for y in (-121.9,-116.2,-85.86,-81.7):
        for i in range(16):
            x=62.8+.79*i
            z=-3.65+.049*i
            box(STONE,(x,y,z),(.94,.37,.55))
    for i in range(13):
        x=64.+i*2.77
        rod('Marquee bulbs',(x,-84.,-3.01+.028*i),(x,-84.,-2.84+.028*i),.089)
    finish()


def lighting():
    # Visible strips are actual meshes with neutral fills for the Blender
    # preview. Custom properties, rather than display RGB, drive film lights.
    for label,(kind,rgb) in SLOTS.items():
        mat=bpy.data.materials.new(label)
        mat.diffuse_color=(*[min(1.,c) for c in rgb],1.)
        mat['journey_kind']=kind
        mat['journey_rgb']=rgb
        mat.use_nodes=True
        shader=mat.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value=mat.diffuse_color
        shader.inputs['Roughness'].default_value=.24 if kind==32 else .67
        if kind in [31,34,35]:
            shader.inputs['Emission Color'].default_value=mat.diffuse_color
            shader.inputs['Emission Strength'].default_value=max(rgb)
        MATERIALS[label]=mat


def survey(root):
    section('90 | Survey context, renderer reads original geometry')
    shell=np.memmap(root/'mesh'/'mesh.bin',dtype='<f4',mode='r').reshape(-1,23)
    # Keep selected surveyed walls and rooftops for scale, excluding trees,
    # high density lattice and ground. The complete set remains in mesh.bin.
    x,y,z=shell[:,0:3].T
    focus=(x>-390)&(x<366)&(y>-190)&(y<451)
    mask=focus&((shell[:,15]==1)|(shell[:,15]==2))
    geometry=shell[mask,:9].reshape(-1,3)
    v,ii=np.unique(geometry,axis=0,return_inverse=True)
    mesh=bpy.data.meshes.new('Survey context')
    mesh.from_pydata(v.tolist(),[],ii.reshape(-1,3).tolist())
    mesh.update()
    obj=bpy.data.objects.new('Survey context',mesh)
    GROUP.objects.link(obj)
    obj.hide_select=True
    mesh.materials.append(MATERIALS['Slates'])


def animation(root):
    section('00 | Camera, one sample per exposure')
    settings=SCENE.render
    settings.resolution_x=1920
    settings.resolution_y=1080
    settings.resolution_percentage=100
    settings.fps=24
    SCENE.unit_settings.system='METRIC'
    SCENE.frame_start=1660
    data=bpy.data.cameras.new('West bank')
    data.sensor_width=36.
    data.sensor_fit='HORIZONTAL'
    data.clip_end=10000.
    cam=bpy.data.objects.new('Lake sweep',data)
    GROUP.objects.link(cam)
    cam.rotation_mode='QUATERNION'
    SCENE.camera=cam
    rows=np.load(root/'camera.npy')
    SCENE.frame_end=SCENE.frame_start+len(rows)-1
    last=None
    for f,row in enumerate(rows,start=SCENE.frame_start):
        cam.location=row[:3]
        mat=Matrix([row[3:6],row[6:9],-row[9:12]]).transposed()
        rot=mat.to_quaternion()
        if last and last.dot(rot)<0:
            rot.negate()
        last=rot.copy()
        cam.rotation_quaternion=rot
        data.lens=.5*data.sensor_width/row[12]
        cam.keyframe_insert('location',frame=f)
        cam.keyframe_insert('rotation_quaternion',frame=f)
        data.keyframe_insert('lens',frame=f)
    SCENE.frame_set(1774)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.clip_end=10000.


def export(root):
    # Use evaluated world matrices and modifiers in the interchange, so
    # edits to the saved Blender objects survive the next render.
    scene=bpy.context.evaluated_depsgraph_get()
    surfaces=[]
    lamps=[]
    for obj in SCENE.objects:
        if not obj.get('journey_surface') or obj.hide_render:
            continue
        ev=obj.evaluated_get(scene)
        mesh=ev.to_mesh()
        mesh.calc_loop_triangles()
        coords=np.zeros((len(mesh.vertices),3),'f4')
        mesh.vertices.foreach_get('co',coords.ravel())
        m=np.asarray(ev.matrix_world,dtype='f4')
        coords=coords@m[:3,:3].T+m[:3,3]
        indices=np.zeros((len(mesh.loop_triangles),3),'i4')
        mesh.loop_triangles.foreach_get('vertices',indices.ravel())
        slots=np.zeros(len(indices),'i4')
        mesh.loop_triangles.foreach_get('material_index',slots)
        for i in np.unique(slots):
            mat=mesh.materials[int(i)]
            k=int(mat['journey_kind'])
            rgb=np.asarray(mat['journey_rgb'])
            verts=coords[indices[slots==i]]
            area=np.linalg.norm(np.cross(verts[:,1]-verts[:,0],verts[:,2]-verts[:,0]),axis=1)
            verts=verts[area>1e-7]
            chunk=np.zeros((len(verts),23),'<f4')
            chunk[:,:9]=verts.reshape(-1,9)
            chunk[:,15]=k
            chunk[:,16:19]=rgb
            chunk[:,19]=list(SLOTS).index(mat.name) if mat.name in SLOTS else 0
            surfaces.append(chunk)
            if k==35:
                # One optical core per unique practical, sampled on a stable
                # 30 cm cell grid to avoid repeated cores on adjacent faces.
                centers=verts.mean(axis=1)
                _,ix=np.unique(np.rint(centers/.3),axis=0,return_index=True)
                points=np.zeros((len(ix),8),'<f4')
                points[:,:3]=centers[ix]
                points[:,3:6]=rgb/max(rgb)
                points[:,6:]=(.136,.67)
                lamps.append(points)
        ev.to_mesh_clear()
    chunks=np.concatenate(surfaces)
    sources=np.concatenate(lamps) if lamps else np.empty((0,8),'<f4')
    if not (np.isfinite(chunks).all() and np.isfinite(sources).all()):
        raise ValueError('non-finite Blender geometry')
    chunks.tofile(root/'mesh'/'detail3d.bin')
    sources.tofile(root/'mesh'/'practicals.bin')
    print('Blender extension',len(chunks),'triangles and',len(sources),'lamp samples')


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    path=Path(args[0]).resolve()
    if '--export-only' not in args:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        SCENE=bpy.context.scene
        lighting()
        terrace()
        tower()
        corner()
        crossings()
        survey(path)
        animation(path)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(path/'Boulevard.blend'),compress=True)
    export(path)
