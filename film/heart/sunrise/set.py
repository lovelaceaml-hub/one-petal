"""The morning camera and light in the surveyed church frame."""
import argparse
import json
from math import atan2, radians
from unittest.mock import patch

import numpy as np
from heart import daylight_set  # Set up the original daylight module search path.
from recut import daylight as day
from . import HOME, vehicles, arrivals
import bpy
import geo
import mats
import scene as S
from mathutils import Vector

# Keep enough movement inside the gate to follow the blossom without
# breaking the vertical lines. North is along the parking bays.
VIEW = dict(pos=(np.array(geo.ORG)+[10.04,-35.2,5.56]).tolist(),
            h=-13.79,p=4.49,r=0.,hfov=51.1,s=0.)
SUN = np.array([.949,-.313,.644])
SUN = SUN/np.linalg.norm(SUN)


def court_mesh(mt,group):
    x = np.linspace(-21.93,21.93,1196)
    d = np.linspace(25.75,2.58,614)
    X,D = np.meshgrid(x,d)
    z = S.lz(X,D)
    # Continuous bilinear survey under the feet. Fine aggregate is in
    # the shader. The guard band sinks into the next pavement mesh.
    fade = np.minimum(21.92-np.abs(X),25.7-D)
    z -= .085*(1.-np.clip((fade-.02)/.415,0,1))
    z += .0014*np.sin(1.6*X+.69*np.sin(2*D))+.0012*np.cos(2.2*D+.56*X)
    grid = np.arange(X.size).reshape(X.shape)
    faces = np.stack((grid[:-1,:-1],grid[:-1,1:],grid[1:,1:],grid[1:,:-1]),-1)
    keep = D[:-1,:-1]>S.curb_d(X[:-1,:-1])-.064
    v = np.stack([X,-D,z],-1).reshape(-1,3)
    return geo.mesh(bpy,'lot_near',v,faces[keep],mt['lot'],True,col=group)


def pavement():
    """Weathered blue-grey bitumen under pale parking and access markings."""
    m = mats.T(bpy,'Court paving')
    maps = day.maps
    p = m.P
    x,y,_ = m.sep(p)
    u = m.m('DIVIDE',m.sub(x,maps.LX0),maps.LX1-maps.LX0)
    v = m.sub(1.,m.m('DIVIDE',m.sub(m.mul(y,-1.),maps.LD0),maps.LD1-maps.LD0))
    tone,white,split,stain,blue = maps.lot_tex(m,m.vec(u,v))
    chip = m.tex(mats.PH+'asphalt_04/Diffuse.jpg',m.mapv(p,.222),True)
    grain = m.tex(mats.PH+'asphalt_floor/Diffuse.jpg',m.mapv(p,.327,(0,0,.735)),True)
    ash = m.mix(m.mr(m.noise(p,.615,4),.32,.65,.33,.76),chip,grain)
    l = m.n('RGBToBW',None,i0=ash).outputs[0]
    field = m.scale((.112,.117,.126),m.mr(l,.007,.4,.62,1.38))
    field = m.scale(field,m.mr(tone,.284,.751,.702,1.21))
    field = m.scale(field,m.mr(m.noise(p,.31,5),.16,.75,.768,1.17))
    field = m.mix(m.mul(split,.375),field,(.015,.014,.011))
    field = m.mix(m.mul(stain,.548),field,(.035,.026,.019))
    # Weathering softens the markings without obscuring access aisles.
    mark = m.mul(m.mr(white,.046,.706),m.mr(m.noise(p,12.5,4),.2,.84,.454,.925))
    field = m.mix(mark,field,(.572,.552,.508))
    field = m.mix(m.mul(blue,.86),field,(.022,.115,.26))
    sand = m.noise(p,117.,3.,.62)
    ridge = m.tex(mats.PH+'asphalt_04/Displacement.png',m.mapv(p,.222))
    up = m.bump(m.add(ridge,m.mul(sand,.43)),.0046)
    up = m.bump(m.mul(split,-1.),.003,.9,up)
    floor = m.out(m.bsdf(field,m.mr(l,.018,.41,.634,.803),up,spec=.261),(.082,.083,.09))
    bpy.data.objects['lot_near'].data.materials[0] = floor


def light():
    sun = bpy.data.objects['Key']
    sun.rotation_euler = Vector(-SUN).to_track_quat('-Z','Y').to_euler()
    sun.data.angle = radians(1.30)
    sun.data.energy = 5.84
    sun.data.color = (1.,.817,.614)
    nt = S.sc.world.node_tree
    sky = next(n for n in nt.nodes if n.type=='TEX_SKY')
    sky.sun_elevation = np.arcsin(SUN[2])
    sky.sun_rotation = atan2(SUN[0],SUN[1])
    sky.aerosol_density = 1.28
    sky.air_density = 1.09
    sky.ozone_density = 1.11
    S.world.bg.inputs[1].default_value = .171
    # Warm light returning through the recessed side doors.
    for source,energy,tag in S.LAMPS:
        if tag in ('room','west'):
            source.energy = energy*(1.53 if tag=='room' else .79)


def build(threads):
    day.populate = vehicles.populate
    # The previous camera was on the centreline. Its detailed pavement
    # stopped halfway across the side view, leaving a triangular patch of
    # the lighter aerial material. Carry the survey out to both edges.
    with patch.object(S,'lot_half',lambda d: np.full_like(np.asarray(d,float),21.92)), \
            patch.object(S,'lot_near',court_mesh):
        s,report = day.stage(threads)
    (HOME/'parked.json').write_text(json.dumps(report))
    pavement()
    light()
    # The original drawing in the east window stays out of the morning shot.
    for ob in bpy.data.objects:
        if ob.name.startswith('potted_plant_02'):
            ob.hide_render = True
    S.quiet()
    S.sc.render.use_persistent_data = True
    S.cy.max_bounces = 6
    S.cy.diffuse_bounces = 3
    S.cy.glossy_bounces = 4
    S.cy.sample_clamp_indirect = 5.
    S.cy.transparent_max_bounces = 13
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--name',default='court')
    ap.add_argument('--size',default=1536,type=int)
    ap.add_argument('--threads',default=3,type=int)
    ap.add_argument('--samples',default=9,type=int)
    ap.add_argument('--people',type=float,nargs='+')
    opt = ap.parse_args()
    build(opt.threads)
    if not opt.people:
        day.expose(HOME/opt.name,opt.size,opt.samples,opt.threads,VIEW)
        return
    cast = arrivals.Visitors(opt.people[0])
    for t in opt.people:
        cast.move(t)
        day.expose(HOME/(opt.name+'-%04d'%round(t*24)),opt.size,opt.samples,opt.threads,VIEW)


if __name__=='__main__':
    main()
