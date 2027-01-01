"""Build two editable Blender scenes and reopen the resulting library.

Run inside a dedicated Blender Python process. The first scene is an original
material and movement study. The second holds bit-for-bit mesh positions for
each supported character. No image textures, linked libraries or drivers.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import math
import sys

import bpy
from mathutils import Vector, Matrix
import numpy as np

FACES = ('main','italic')
WALL = 0.047


def paths(args):
    return {key:dict(np.load(args.assets/(key+'.npz'),allow_pickle=False)) for key in FACES}


def collection(scene,name):
    coll = bpy.data.collections.new(name)
    scene.collection.children.link(coll)
    return coll


def obj(coll,name,data=None,location=(0,0,0)):
    instance = bpy.data.objects.new(name,data)
    coll.objects.link(instance)
    instance.location = location
    return instance


def stage(scene):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 64
    scene.cycles.max_bounces = 5
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .02
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 1
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.fps_base = 1.
    scene.render.filepath = '//checks/letter_'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '16'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    world = bpy.data.worlds.new(scene.name+'  ·  ambient')
    if world.node_tree is None:
        world.use_nodes = True
    node = world.node_tree.nodes.get('Background')
    node.inputs['Color'].default_value = (.28,.36,.57,1)
    node.inputs['Strength'].default_value = .26
    scene.world = world


def material(name,col,metal,rough,coat=.12,emission=0.):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    m.diffuse_color = (*col,1.)
    m.metallic = metal
    m.roughness = rough
    node = m.node_tree.nodes.get('Principled BSDF')
    for key,value in [('Base Color',m.diffuse_color),('Metallic',metal),
                      ('Roughness',rough),('Coat Weight',coat),('Coat Roughness',.145),
                      ('Emission Color',m.diffuse_color),('Emission Strength',emission)]:
        node.inputs[key].default_value = value
    return m


def palette():
    return {
        'main':material('01   Moonlit porcelain',(.73,.68,.565),.51,.23,.22),
        'italic':material('02   Pale apricot',(.91,.66,.34),.35,.22,.24,.11),
        'rim':material('03   Champagne roll',(.80,.50,.265),.83,.18,.07),
        'wall':material('04   Warm bronze',(.29,.14,.08),.60,.28),
        'back':material('05   Dusk',(.009,.018,.040),.16,.51,0.),
        'line':material('06   Filament',(.79,.44,.22),.72,.18,.18,.16),
    }


def geometry(key,ch,p,idx,materials):
    name = f'{key.title()}   U+{ord(ch):04X}   {ch}'
    v0,v1 = p['first_v'][idx:idx+2]
    f0,f1 = p['first_f'][idx:idx+2]
    if v0==v1 or f0==f1:
        raise ValueError('A blank space has no mesh')
    v = p['v'][v0:v1]
    f = p['f'][f0:f1]-v0
    n = p['n'][f0:f1].reshape((-1,3))
    kind = p['kind'][f0:f1]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(v.tolist(),[],f.tolist(),shade_flat=False)
    mesh.update()
    if mesh.validate(verbose=False,clean_customdata=False):
        raise ValueError(f'Blender corrected {name}')
    for mat in [materials[key],materials['rim'],materials['wall']]:
        mesh.materials.append(mat)
    zones = np.array([0,1,2,1,2],'i4')[kind]
    mesh.polygons.foreach_set('material_index',zones)
    attr = mesh.attributes.new('surface_region','INT','FACE')
    attr.data.foreach_set('value',kind.astype('i4'))
    mesh.normals_split_custom_set(n.tolist())
    mesh['character'] = str(ch)
    mesh['glyph_key'] = key
    mesh['advance'] = float(p['advance'][idx])
    mesh['radius'] = float(p['radius'][idx])
    mesh['depth'] = float(p['depth'])
    mesh['face_name'] = str(p['font'])
    mesh['weight'] = int(p['weight'])
    mesh['kerning_to_next'] = ' '.join(
        f'U+{ord(other):04X}={val:.6f}' for other,val in zip(p['chars'],p['kern'][idx]) if val)
    mesh.update()
    return mesh


def light(coll,name,location,target,energy,color,size,height):
    data = bpy.data.lights.new(name,'AREA')
    data.color = color
    data.energy = energy
    data.shape = 'RECTANGLE'
    data.size = size
    data.size_y = height
    data.spread = math.radians(135)
    light_obj = obj(coll,name,data,location)
    aim(light_obj,target)
    return light_obj


def aim(o,point):
    z = (o.location-Vector(point)).normalized()
    x = Vector((0.,1.,0.)).cross(z).normalized()
    y = z.cross(x)
    o.rotation_euler = Matrix((x,y,z)).transposed().to_euler('XYZ', o.rotation_euler)


def board(coll,mat,w,h,z):
    data = bpy.data.meshes.new(coll.name+'  ·  backcloth')
    data.from_pydata([(-w,-h,z),(w,-h,z),(w,h,z),(-w,h,z)],[],[(0,1,2,3)])
    data.materials.append(mat)
    return obj(coll,data.name,data)


def make_library(source,materials,inventory):
    lib = bpy.data.scenes.new('02   The alphabet')
    stage(lib)
    lib.frame_start = 1
    lib.frame_end = 1
    lib.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .68
    lookup = {}
    for key,p in inventory.items():
        label = f'{str(p["font"])}   ·   {int(p["weight"])}'
        coll = collection(lib,label)
        coll['weight'] = int(p['weight'])
        coll['space_advance'] = float(p['advance'][list(p['chars']).index(' ')])
        coll['license'] = 'SIL Open Font License 1.1'
        for i,ch in enumerate(p['chars']):
            if ch == ' ':
                continue
            mesh = geometry(key,ch,p,i,materials)
            lookup[key,str(ch)] = mesh
            row = (0 if key=='main' else 2) if i<26 else 4 if i<52 and key=='italic' else 6
            index = i if i<26 else i-26 if row==4 else i-(27 if key=='main' else 53)
            row += index//13
            col = index%13
            if row==6:
                col = 2+index if key=='main' else 8+index
                y = -4.92
            else:
                y = 4.68-row*1.60
            x = (col-6)*1.51 - p['advance'][i]/2
            obj(coll,mesh.name,mesh,(x,y,0))
    base = collection(lib,'Grid   ·   lights and camera')
    board(base,materials['back'],26,16,-.18)
    cam = obj(base,'Alphabet   ·   orthographic',bpy.data.cameras.new('Alphabet lens'),(0,.43,30))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 22.3
    lib.camera = cam
    light(base,'Grid   ·   tall softbox',(-2,5,12),(0,0,0),2260,(.99,.94,.88),19,9)
    light(base,'Grid   ·   edge',(8,-3,4),(0,0,0),610,(.85,.79,1.),6,10)
    for path in sorted(source.glob('OFL-*.txt')):
        txt = bpy.data.texts.new(path.name)
        txt.write(path.read_text(encoding='utf-8'))
        txt.use_fake_user = True
    return lookup


def word(coll,label,text,key,inventory,lookup,size,track):
    p = inventory[key]
    indices = [list(p['chars']).index(c) for c in text]
    starts = []
    x = 0.
    for j,idx in enumerate(indices):
        starts.append(x)
        x += float(p['advance'][idx])
        if j+1<len(indices):
            x += float(p['kern'][idx,indices[j+1]]) + track
    ctl = obj(coll,label)
    ctl.empty_display_type = 'PLAIN_AXES'
    ctl.empty_display_size = .25
    ctl['copy'] = text
    ctl['cap_size'] = size
    ctl['tracking_in_caps'] = track
    ctl['width_in_caps'] = float(x)
    ctl.scale = (size,size,size)
    for j,(pos,ch) in enumerate(zip(starts,text)):
        if ch==' ':
            continue
        gl = obj(coll,f'{label}  {j+1:02d}  {ch}',lookup[key,ch])
        gl.parent = ctl
        gl.location = (float(pos-x/2),0.,0.)
    return ctl


def pose(o,f,t,rot):
    o.location = t
    o.rotation_euler = tuple(math.radians(v) for v in rot)
    for path in ['location','rotation_euler']:
        o.keyframe_insert(data_path=path,frame=f)


def study(scene,inventory,lookup,materials):
    scene.name = '01   East to west'
    stage(scene)
    scene.frame_start = 1
    scene.frame_end = 96
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = .36
    letters = collection(scene,'01   Words   ·   linked to the alphabet')
    decor = collection(scene,'02   Filament and backdrop')
    lamps = collection(scene,'03   Lights and lens')
    cam = obj(lamps,'Camera   ·   56 mm',bpy.data.cameras.new('Study lens'))
    cam.data.lens = 56
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 1.4
    cam.data.dof.aperture_blades = 9
    scene.camera = cam
    for f,x,y,z,focus in [(1,-1.26,.64,10.,10.4),(28,-.83,.20,9.1,9.15),
                        (49,0.,-.25,8.6,8.5),(70,.72,.0,9.2,9.3),(96,1.29,.46,9.5,9.8)]:
        cam.location = (x,y,z)
        aim(cam,(0,0,-.08))
        cam.keyframe_insert(data_path='location',frame=f)
        cam.keyframe_insert(data_path='rotation_euler',frame=f)
        cam.data.dof.focus_distance = focus
        cam.data.dof.keyframe_insert(data_path='focus_distance',frame=f)
    board(decor,materials['back'],14,9,-2.95)
    east = word(letters,'A   Display','EAST','main',inventory,lookup,1.30,.014)
    left = word(letters,'A   Voice','from the','italic',inventory,lookup,.32,.006)
    west = word(letters,'B   Display','WEST','main',inventory,lookup,1.23,.013)
    right = word(letters,'B   Voice','to the','italic',inventory,lookup,.34,.006)
    for f,t,rot in [(1,(1.56,-1.26,-1.3),(7,-28,3)),(18,(.16,-.74,-.15),(-5,-14,1.9)),
                    (31,(-.06,-.76,0.),(-1,-6,.4)),(38,(-.42,-.88,.14),(1,5,-1.3)),
                    (49,(-3.55,-1.31,.89),(4,41,-5)),(64,(-7.62,-2.30,1.35),(7,63,-8))]:
        pose(east,f,t,rot)
    for f,t,rot in [(1,(-.86,1.5,.38),(0,-13,3)),(17,(-1.30,.803,.58),(0,-12,2)),
                    (32,(-1.25,.775,.72),(0,-8,2)),(40,(-1.34,.734,.94),(0,0,2)),
                    (52,(-5.4,1.54,1.85),(1,45,-6))]:
        pose(left,f,t,rot)
    for f,t,rot in [(33,(7.55,.02,-1.91),(14,-65,6)),(49,(2.19,-.25,-.91),(7,-44,6)),
                    (60,(.31,-.65,-.30),(2,-11,2)),(73,(.03,-.74,-.06),(-2,1,1.5)),
                    (84,(-.15,-.76,.03),(-4,8,.47)),(96,(-.45,-.81,.31),(-7,14,-.8))]:
        pose(west,f,t,rot)
    for f,t,rot in [(40,(5.73,1.60,.22),(8,-35,7)),(54,(2.3,1.08,.42),(0,-12,5)),
                    (62,(1.63,.766,.63),(1,-3,3)),(76,(1.30,.73,.76),(1,5,2)),
                    (96,(1.24,.71,.89),(-2,9,-.1))]:
        pose(right,f,t,rot)
    light(lamps,'Key   ·   north window',(-3.4,4.4,5.2),(0,0,0),520,(.86,.93,1.),5.6,3.1)
    light(lamps,'Edge   ·   rose',(-3.96,-1.44,.25),(0,0,-.45),128,(1.,.31,.24),1.65,4.2)
    light(lamps,'Edge   ·   blue',(5.1,.63,-1.26),(0,0,-.45),218,(.20,.56,1.),1.42,3.0)
    light(lamps,'Backdrop   ·   bounce',(0,3.42,-.8),(1.,1.,-2.95),214,(.1,.52,1.),3.9,2.1)
    highlight = light(lamps,'Reflection   ·   travelling strip',(-4,0,4),(0,0,0),93,(1.,.74,.42),.35,5.24)
    for f,x in [(1,-5.),(26,.6),(47,5.1),(53,-5.),(70,-.8),(95,4.6)]:
        highlight.location = (x,.0,4.7)
        aim(highlight,(x*.5,0,.0))
        highlight.keyframe_insert(data_path='location',frame=f)
        highlight.keyframe_insert(data_path='rotation_euler',frame=f)
    path = bpy.data.curves.new('Silk   ·   sweep','CURVE')
    path.dimensions = '3D'
    path.resolution_u = 32
    path.bevel_depth = .006
    path.bevel_resolution = 3
    path.materials.append(materials['line'])
    spline = path.splines.new('BEZIER')
    spline.bezier_points.add(5)
    for pt,coord in zip(spline.bezier_points,[
        (-8,-2.20,-.58),(-2.45,-1.19,-.98),(-.51,-.94,-.43),
        (1.63,-.62,.84),(3.35,.28,1.10),(6.1,2.64,-.48)]):
        pt.co = coord
        pt.handle_left_type = 'AUTO'
        pt.handle_right_type = 'AUTO'
    silk = obj(decor,'Thread   ·   foreground crossing',path)
    for f,t,rot in [(1,(.27,-.46,.1),(0,0,-2)),(27,(0,.0,.0),(0,0,0)),
                    (49,(-.48,.39,-.05),(4,11,7)),(78,(-1.02,.04,.0),(4,2,-7)),
                    (96,(-1.14,-.18,.1),(4,0,-9))]:
        pose(silk,f,t,rot)
    for f,name in [(1,'Turn in'),(27,'From the east'),(49,'Exchange'),(74,'To the west'),(96,'Hold')]:
        scene.timeline_markers.new(name,frame=f)
    scene.frame_set(27)


def describe(scene):
    note = bpy.data.texts.new('00   Start here')
    note.write("""ONE PETAL   /   EDGE AND LIGHT

Scene 01 is an editable four-second material study. Scene 02 is the alphabet.
The demonstration has its own 1 to 96 clock at 24 fps. Use the film record
for actual shot times and poses. Each word is a parent and each glyph is
a linked instance of a mesh in scene 02. Duplicate data before editing a
single letter. Keyframe the empty for the line or a child for one character.

Local origin is the baseline pen. Local +Y is up. A nominal cap is 1 unit.
The face is at z 0 with thickness 0.047 towards -Z. Attribute surface_region
marks front (0), front roll (1), wall (2), rear roll (3) and back (4).
Space is a pen advance stored on each library collection. The character,
font, advance, kerning and edge radius are recorded on each glyph mesh.
Two OFL texts are packed below. The source fonts travel beside this file.
No fonts, imagery, plugins or scripts have to load when the file opens.
""")
    note.use_fake_user = True
    scene['notes'] = 'Open 00   Start here in the text editor.'
    scene['status'] = 'Independent material study. See the separate film timing record.'
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type == 'VIEW_3D':
                view = area.spaces.active
                view.region_3d.view_perspective = 'CAMERA'
                view.overlay.show_overlays = False
                view.shading.type = 'SOLID'
                view.shading.color_type = 'MATERIAL'
                view.shading.light = 'STUDIO'
            elif area.type == 'TEXT_EDITOR':
                area.spaces.active.text = note


def verify(file,inventory):
    bpy.ops.wm.open_mainfile(filepath=str(file),use_scripts=False)
    library = bpy.data.scenes['02   The alphabet']
    if len(library.objects)<86 or bpy.data.libraries or bpy.data.filepath!=str(file):
        raise ValueError('Missing alphabet or unexpected linked library')
    checked = 0
    worst = 1.
    for item in library.objects:
        if item.type != 'MESH' or not item.data.get('glyph_key'):
            continue
        geo = item.data
        p = inventory[geo['glyph_key']]
        i = list(p['chars']).index(geo['character'])
        v0,v1 = p['first_v'][i:i+2]
        f0,f1 = p['first_f'][i:i+2]
        native_v = np.empty((v1-v0,3),'f4')
        native_f = np.empty((f1-f0,3),'i4')
        native_n = np.empty((f1-f0,3,3),'f4')
        geo.vertices.foreach_get('co',native_v.ravel())
        geo.loops.foreach_get('vertex_index',native_f.ravel())
        geo.corner_normals.foreach_get('vector',native_n.ravel())
        if not np.array_equal(native_v,p['v'][v0:v1]) or not np.array_equal(native_f,p['f'][f0:f1]-v0):
            raise ValueError('Geometry changed after reopening')
        minimum = float((native_n*p['n'][f0:f1]).sum(axis=2).min())
        if minimum<.999:
            raise ValueError(f'Normal changed for {geo.name}, {minimum}')
        worst = min(worst,minimum)
        checked += 1
    expected = sum(len(p['chars'])-1 for p in inventory.values())
    if checked!=expected:
        raise ValueError('Missing glyphs')
    print(f'Blender {bpy.app.version_string} reopened {checked} glyphs. Minimum normal alignment {worst:.8f}')


def render(args):
    sc = bpy.data.scenes['01   East to west']
    args.proof.mkdir(exist_ok=True,parents=True)
    for number in args.frames:
        scene = sc if number else bpy.data.scenes['02   The alphabet']
        scene.frame_set(number or 1)
        scene.render.resolution_percentage = args.percent
        scene.render.filepath = str(args.proof/f'study_{number:02d}.png')
        scene.cycles.samples = args.samples
        scene.cycles.use_denoising = True
        bpy.ops.render.render(write_still=True,scene=scene.name)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('assets',type=Path)
    cli.add_argument('--check-only',action='store_true')
    cli.add_argument('--proof',type=Path)
    cli.add_argument('--frames',nargs='+',type=int,default=[27,49,74,0])
    cli.add_argument('--samples',type=int,default=10)
    cli.add_argument('--percent',type=int,default=50)
    args = cli.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    args.assets = args.assets.resolve()
    args.source = args.source.resolve()
    data = paths(args)
    file = args.assets/'Letters.blend'
    if not args.check_only:
        if file.exists():
            raise FileExistsError('Use a fresh destination')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        materials = palette()
        lookup = make_library(args.source,materials,data)
        study(scene,data,lookup,materials)
        describe(scene)
        bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True,relative_remap=False)
    verify(file,data)
    if args.proof:
        args.proof = args.proof.resolve()
        render(args)


if __name__=='__main__':
    main()
