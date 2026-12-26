"""New daylight camera at the modeled building. Uses the original survey coordinates."""
import argparse, json, math, os, sys
from pathlib import Path
import numpy as np
HD=Path(__file__).resolve().parents[1]/'vegas'/'hd'
sys.path[:0]=[str(HD),str(HD.parent),str(HD.parent.parent)]
import scene as S, site_ as site, front, shot, maps, mats, bpy, cv2, OpenEXR
from geo import EX, YWL, ORG
from mathutils import Vector
cv2.setNumThreads(1)

from day_camera import SUN,CAMERA
# Paint has a natural mix of a few strong colours with the neutral finishes.
CARS=['e6e4dc','ece9e2','a9acb0','253449','75787e','4a515c','f2f1eb','1f2430',
      '91352b','bcc0c6','333536','d9d6cf','2b4b68','4f5e55','ddd1b6','79534f']

def parking():
    """World x,y and yaw, using line centres on both sides of the two access aisles."""
    # The near row uses the painted walk and the existing curb stops in the building frame.
    for x in (-16.33,-13.74,-11.05,-8.10,-3.65,-1.21,1.26,3.62,7.47,11.55,15.96,18.71,21.46,24.21):
        yield EX+x,YWL-5.69,90.,0
    for j,(a,b,k,l,p,d) in enumerate(site.stall_rows()):
        if j not in (0,1,2,3,4,5,6,17,18):continue
        for u in np.arange(a+p/2,b-p/2+.14,p):
            x,y=(u,(k+l)*.5) if not d else ((k+l)*.5,u)
            yield float(x),float(y),0. if d else 90.,j+1

def populate(mt):
    rng=np.random.default_rng(583)
    for o in list(bpy.data.objects):
        if not o.name.startswith('car_') or o.location.z < -20:continue
        x,y,z=o.location
        if (-25.8<x<38.5 and -72<y<-15.5) or (13.8<x<35.2 and -17<y<21):
            o.hide_render=True
    group=S.coll('Morning parking')
    bases={n:bpy.data.objects.get('car_'+n) for n in site.KIND}
    for n in bases:
        if bases[n] is None:bases[n]=site.real_car(n,mt,group)
    report=[]
    for i,(x,y,a,j) in enumerate(parking()):
        kind=rng.choice(site.KIND,p=[.31,.35,.08,.07,.13,.06])
        if j==0 and abs(x-EX)<8:
            kind=['sedan','sedan80','sedan83','sedan','suv'][i-4]
        if j==0 and abs(x-EX)<3:kind='sedan'
        x+=float(rng.uniform(-.058,.058));y+=float(rng.uniform(-.065,.065))
        # A nose-in and a backed-in row face different directions.
        angle=math.radians(a+(180 if rng.random()<(.3 if j in (0,1,3) else .71) else 0)+rng.normal(0,.885))
        tint=CARS[int(rng.integers(len(CARS)))]
        if j==0:tint=('313748','d8d8d0','793e35','e2dfd7','2d3e54','cbcaca','465260','eceae1','773932','ccd0d4','282f35','ffffff','433637','958b81')[i]
        col=(np.array(list(bytes.fromhex(tint)))/255.)**2.2
        scale=float(rng.uniform(.948,.994))
        if j==0:scale=min(scale,.962)
        r=2.*scale;dx=r*math.cos(angle);dy=r*math.sin(angle)
        z0,z1=[float(S.gz(x+d*dx,y+d*dy)) for d in (-1,1)]
        site.inst(bases[kind],(x,y,(z0+z1)*.5-.004),angle,scale,group,col,tilt=(0,math.atan2(z0-z1,2*r)))
        report.append([x,y,angle,kind,scale,j])
    print('Filled',len(report),'stalls',flush=True)
    return report

def morning():
    S.light(.24,dict.fromkeys(S.ON,0.)|{'room':.8,'west':.43},0.,0.)
    S.VAL['city'].outputs[0].default_value=0.
    w=S.sc.world;t=w.node_tree;bg=S.world.bg
    q=next(n for n in t.nodes if n.type=='TEX_SKY')
    q.sun_elevation=math.radians(34.0);q.sun_rotation=math.radians(121);q.sun_disc=False
    q.aerosol_density=1.12;q.ozone_density=1.15;q.air_density=1.05
    t.links.new(q.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.18
    sun=bpy.data.lights.new('Morning','SUN');sun.energy=5.0;sun.color=(1.,.875,.697);sun.angle=math.radians(1.45)
    o=bpy.data.objects.new('Key',sun);S.sc.collection.objects.link(o)
    o.rotation_euler=Vector([-v for v in SUN]).to_track_quat('-Z','Y').to_euler()

def stage(threads):
    original=front.door
    def open_doors(*args,**kw):
        # Open the two recessed porch doors, leaving the side lights and jambs.
        if len(args)>8 or kw.get('xf') is not None:return
        return original(*args,**kw)
    front.door=open_doors
    try:
        s=shot.Shot(threads,'near')
    finally:front.door=original
    for o in bpy.data.objects:
        if (o.location-Vector(ORG)-Vector((1.52,-.75,.16))).length<.015:
            o.location=Vector(ORG)+Vector((0.,-1.8,.16))
    report=populate(s.MT)
    morning()
    return s,report

def preview(rgb,ev):
    x=np.maximum(0,rgb*2.**ev)
    z=x*(2.51*x+.03)/(x*(2.43*x+.59)+.14)
    return np.uint8(255*np.clip(z,0,1)**(1/2.2)+.5)
def expose(out,w,spp,threads,c=CAMERA):
    sc=S.sc; cy=S.cy
    h=w*9//16
    S.pose(c,w,h,None)
    cy.samples=spp;cy.adaptive_min_samples=min(10,spp);cy.adaptive_threshold=.012
    cy.use_denoising=False;cy.max_bounces=5;cy.diffuse_bounces=2;cy.glossy_bounces=3
    cy.seed=125;t=sc.view_layers[0];t.use_pass_z=True
    r=sc.render;r.use_motion_blur=False;r.resolution_x=w;r.resolution_y=h;r.resolution_percentage=100
    r.image_settings.exr_codec='ZIP'
    r.filepath=str(out)+'.exr'
    bpy.ops.render.render(write_still=True)
    x=S.rdexr(r.filepath)
    print('Read EXR',x.shape,np.median(x[:,:,0]),flush=True)
    z=S.denoise(x,threads)
    np.save(str(out)+'.npy',z)
    for k in (-2,0):
        cv2.imwrite(str(out)+str(k)+'.png',preview(z,k)[:,:,::-1])
    print('Ready',out,flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--size',type=int,default=800)
    p.add_argument('--samples',type=int,default=4);p.add_argument('--threads',type=int,default=2);p.add_argument('--save',action='store_true')
    a=p.parse_args();a.out.parent.mkdir(exist_ok=True,parents=True)
    print('Preparing',flush=True);s,report=stage(a.threads)
    (a.out.parent/'parked.json').write_text(json.dumps(report))
    print('Built',len(bpy.data.objects),flush=True)
    expose(a.out,a.size,a.samples,a.threads)
    if a.save:bpy.ops.wm.save_as_mainfile(filepath=str(a.out)+'.blend',compress=True)
if __name__=='__main__':main()
