"""Daylight parking replacement for the return to the church."""
from pathlib import Path
import os
import math
import numpy as np
from .coach import Coach
from .fleet import DESIGNS, arrange


def materials():
    """Physical finishes remain shared across all eight designs and their instances."""
    import bpy
    def surface(name,color,rough,metal=0.,coat=0.,glaze=0.):
        m = bpy.data.materials.new('Morning '+name)
        m.use_nodes = True
        t = m.node_tree
        b = t.nodes.get('Principled BSDF')
        b.inputs['Metallic'].default_value = metal
        b.inputs['Roughness'].default_value = rough
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = .097
        if color is None:
            # Light scatter in the clear coat and a hint of road dust choose a
            # different blend for each panel and vehicle via world space noise.
            noise = t.nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value = 4.
            noise.inputs['Detail'].default_value = 3.
            tex = t.nodes.new('ShaderNodeNewGeometry')
            t.links.new(tex.outputs['Position'],noise.inputs['Vector'])
            info = t.nodes.new('ShaderNodeObjectInfo')
            mix = t.nodes.new('ShaderNodeMixRGB')
            k = t.nodes.new('ShaderNodeMath')
            k.operation = 'MULTIPLY'
            k.inputs[1].default_value = .084
            t.links.new(noise.outputs['Fac'],k.inputs[0])
            t.links.new(k.outputs[0],mix.inputs[0])
            t.links.new(info.outputs['Color'],mix.inputs[1])
            mix.inputs[2].default_value = (.178,.156,.134,1.)
            t.links.new(mix.outputs[0],b.inputs['Base Color'])
        else:
            b.inputs['Base Color'].default_value = (*color,1.)
        if glaze:
            # Thin glass transmits the seat silhouettes while the exterior
            # side reflects the walls, neighbours and the sky at grazing angles.
            transparent = t.nodes.new('ShaderNodeBsdfTransparent')
            transparent.inputs[0].default_value = (.505,.602,.685,1)
            fresnel = t.nodes.new('ShaderNodeFresnel')
            fresnel.inputs['IOR'].default_value = 1.52
            amount = t.nodes.new('ShaderNodeMath')
            amount.operation = 'SUBTRACT'
            amount.inputs[0].default_value = glaze
            t.links.new(fresnel.outputs[0],amount.inputs[1])
            combine = t.nodes.new('ShaderNodeMixShader')
            t.links.new(amount.outputs[0],combine.inputs[0])
            t.links.new(b.outputs[0],combine.inputs[1])
            t.links.new(transparent.outputs[0],combine.inputs[2])
            t.links.new(combine.outputs[0],t.nodes.get('Material Output').inputs[0])
        return m
    return [surface('Clear coat',None,.261,.26,.74),
            surface('Sidewall',(.011,.012,.014),.746),
            surface('Smoked glass',(.006,.014,.022),.087,.18,.47,.515),
            surface('Mirror',(.763,.782,.814),.121,.96),
            surface('Cladding',(.021,.024,.028),.49,.041),
            surface('Running lamp',(.728,.777,.861),.16,.31,.45),
            surface('Tail glass',(.541,.005,.011),.163,.14,.79),
            surface('Black pearl',(.007,.011,.014),.224,.38,.56),
            surface('Vent',(.003,.004,.007),.666,.11),
            surface('Recess',(.006,.009,.011),.619),
            surface('Alloy',(.587,.616,.652),.182,.93),
            surface('Upholstery',(.066,.058,.052),.642),
            surface('Projector',(.08,.104,.132),.155,.48,.76),
            surface('Sky roof',(.005,.009,.016),.105,.165,.67,.162),
            surface('Brushed',(.285,.296,.319),.34,.71),
            surface('Red bezel',(.084,.003,.007),.237,.08,.52)]


def library(group,export=None,kinds=None):
    import bpy
    import geo
    paints = materials()
    bases = {}
    proxies = {}
    for name in kinds or DESIGNS:
        v,q,ids,shadow,tri = Coach(name).build()
        m = geo.mesh(bpy,'morning_'+name,v,q,None,False,loc=(0,0,-500),col=group)
        me = m.data
        assert len(me.polygons)==len(q)
        for mat in paints:
            me.materials.append(mat)
        me.polygons.foreach_set('material_index',ids)
        me.polygons.foreach_set('use_smooth',np.full(len(q),True))
        me.set_sharp_from_angle(angle=math.radians(42))
        m.hide_render = True
        bases[name] = m
        proxies[name+'_v'] = shadow
        proxies[name+'_t'] = tri
    if export:
        export = Path(export)
        export.parent.mkdir(parents=True,exist_ok=True)
        np.savez(export,**proxies)
    return bases


def place(group,layout,zfunc,export=None):
    """Slope under all four wheels determines ride angle and suspension sag."""
    import site_
    bases = library(group,export,sorted(set(record[3] for record,_ in layout)))
    for (x,y,angle,kind,scale,row),col in layout:
        c = DESIGNS[kind]
        cosine,sine = math.cos(angle),math.sin(angle)
        a,b = c.wheelbase*.5*scale,c.track*.5*scale
        low = np.array([[zfunc(x+u*cosine-w*sine, y+u*sine+w*cosine)
                         for w in (-b,b)] for u in (-a,a)])
        pitch = math.atan2(low[0].mean()-low[1].mean(),2*a)
        roll = math.atan2(low[:,1].mean()-low[:,0].mean(),2*b)
        z = low.mean()-.004-abs(low[0,0]+low[1,1]-low[0,1]-low[1,0])*.125
        site_.inst(bases[kind],(x,y,z),angle,scale,group,col,tilt=(roll,pitch))
    return [record for record,_ in layout]


def populate(mt,export=None):
    """Install as daylight.populate. The caller writes its usual parked.json."""
    import bpy
    import scene
    from recut import daylight
    from shapely.geometry import Point, Polygon
    from shapely.ops import unary_union
    layout = arrange(daylight.parking())
    # Include the two far western stalls. The old rectangular hide mask stopped
    # short of those, allowing a background car to overlap a new placement.
    footprints = []
    for (x,y,angle,kind,scale,row),_ in layout:
        h,w,_ = DESIGNS[kind].envelope*scale
        co,si = math.cos(angle),math.sin(angle)
        corners = np.array([[-h,-w],[h,-w],[h,w],[-h,w]])
        footprints.append(Polygon(corners @ np.array([[co,si],[-si,co]])+[x,y]))
    if any(a.intersects(b) for i,a in enumerate(footprints) for b in footprints[i+1:]):
        raise ValueError('Overlapping parking rectangles')
    near = unary_union(footprints).buffer(2.32)
    for ob in list(bpy.data.objects):
        if not ob.name.startswith('car_') or ob.location.z < -20:
            continue
        x,y,_ = ob.location
        if (-25.8<x<38.5 and -72<y<-15.5) or (13.8<x<35.2 and -17<y<21) or near.contains(Point(x,y)):
            ob.hide_render = True
    if export is None:
        export = Path(os.environ['ONE_PETAL_WORK'])/'daylight'/'cars.npz'
    return place(scene.coll('Morning parking'),layout,scene.gz,export)
