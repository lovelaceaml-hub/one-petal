"""Private preview of the morning vehicles without rebuilding the church."""
import argparse
import json
import sys
from pathlib import Path
import resource, time
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'recut'))
from recut import daylight as day
from heart.cars import populate, place, DESIGNS
import bpy, geo, scene as S


def surroundings(native):
    asphalt = bpy.data.materials.new('Asphalt')
    asphalt.use_nodes = True
    bsdf = asphalt.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (.128,.133,.145,1)
    bsdf.inputs['Roughness'].default_value = .783
    x,y = np.meshgrid(np.linspace(-62,61,220),np.linspace(-90,40,180))
    z = S.gz(x,y) if native else np.zeros_like(x)
    p = geo.M('surface',asphalt)
    p.grid(np.stack([x,y,z],axis=-1))
    v,q,_,_ = p.arrays()
    geo.mesh(bpy,'Ground',v,q,asphalt,True,loc=[0,0,0])
    if native:
        p = geo.M('wall',asphalt)
        p.rbox(-17.37,26.83,.1,3.,.15,6.45)
        p.rbox(-7.93,7.2,-2.77,.1,2.96,3.45)
        p.rbox(-3.6,3.6,-2.7,.1,.154,6.59)
        for x in (-7.92,-3.74,2.99,6.38):
            p.rbox(x,x+.78,-2.63,-1.69,.13,2.96)
        p.rbox(-19,28,-2.8,1.0,-.22,.145)
        mat = bpy.data.materials.new('Wall')
        mat.use_nodes = True
        mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (.61,.56,.533,1.)
        v,q,_,_ = p.arrays()
        geo.mesh(bpy,'Facade',v,q,mat,False,loc=geo.ORG)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('path',type=Path)
    ap.add_argument('--width',type=int,default=1280)
    ap.add_argument('--samples',type=int,default=6)
    ap.add_argument('--kind',choices=list(DESIGNS))
    ap.add_argument('--reverse',action='store_true')
    args = ap.parse_args()
    start = time.monotonic()
    args.path.parent.mkdir(exist_ok=True,parents=True)
    S.reset(1)
    S.world()
    S.camera()
    surroundings(args.kind is None)
    if args.kind:
        angle = np.pi if args.reverse else 0.
        col = np.array([.32,.469,.638])
        place(S.coll('Studio'), [([0.,0.,angle,args.kind,1.,0],col)],lambda x,y: 0.)
        # The three-quarter view shows both the glazing and the visible end.
        pos = [6.49,-5.26,2.54]
        camera = day.CAMERA|dict(pos=pos,h=-50.954,p=11.43,hfov=40.)
    else:
        report = populate(None,args.path.with_suffix('.npz'))
        args.path.with_suffix('.json').write_text(json.dumps(report))
        camera = day.CAMERA
    S.quiet()
    day.morning()
    day.expose(args.path,args.width,args.samples,1,camera)
    print('Time and peak RSS in KiB',round(time.monotonic()-start,2),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__=='__main__':
    main()
