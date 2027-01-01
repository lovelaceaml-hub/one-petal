"""Use the survey and the film engines with continuous six-axis cameras.

Each invocation uses one region. The two existing renderers have overlapping
module names, so a process handles only one of the two engines at a time.
"""
import argparse, os, sys, tempfile, subprocess, time
from pathlib import Path
import numpy as np
from PIL import Image
from heart.measures import camera, control, cam_text
ROOT=Path(__file__).resolve().parents[1]
def setup(section):
    pc=section=='paris'
    sys.path.insert(0,str(ROOT/'world'/('pc' if pc else 'wg')))
    import film as original
    if pc:
        original.ready({'paris'})
        # This lens continues under the tower. The former clouds masked a cut.
        original.look.BANKS=[]
        file=original.CACHE+'/paris/scene.txt'
    else:
        original.ready()
        file=original.CACHE+'/full/scene_'+section+'.txt'
    return original.look,file

def settings(look,folder,section,i,w,h,spp,denoise,shutter):
    t=i/24
    lamp=control(section,t)
    folder.mkdir()
    path=str(folder)
    extra=look.extras(lamp,path) if section=='wall' else ''
    f=Path(look.frame_file(i,w,h,spp,path+'/light.npy',path,
        denoise=denoise,adapt=.010,bounces=4 if section=='paris' else 2,
        extra=extra,t=lamp))
    source=f.read_text().splitlines()
    k=cam_text(section,t,shutter)
    _,_,lens=camera(section,t)
    content=[line for line in source if not line.startswith(('cam ','tan '))]
    content+=['tan %.9g'%np.tan(np.deg2rad(lens/2)),k]
    f.write_text('\n'.join(content)+'\n')
    return f

def trace(section,frames,output,w=1920,spp=None,threads=2,shutter=150):
    look,file=setup(section)
    frames=list(dict.fromkeys(frames))
    output=Path(output)
    output.mkdir(exist_ok=True,parents=True)
    h=w*9//16
    if spp is None:spp={'paris':56,'wall':32,'giza':32}[section]
    if not frames:raise ValueError('empty request')
    with tempfile.TemporaryDirectory() as tmp:
        allframes=[]
        for i in frames:
            fd=Path(tmp)/str(i)
            allframes.append(settings(look,fd,section,i,w,h,spp,.90 if spp>=24 else .99,shutter))
        p=subprocess.Popen([look.BIN,file,*allframes],
              env=dict(os.environ,WG_THREADS=str(threads)),stdout=sys.stdout)
        try:
            for i in frames:
                d=Path(tmp)/str(i)
                path=d/'light.npy'
                while not path.is_file():
                    if p.poll() is not None and not path.is_file():
                        raise RuntimeError('trace failed %d at frame %d'%(p.returncode,i))
                    time.sleep(.15)
                pixels=np.load(path)
                if pixels.shape!=(h,w,3) or not np.isfinite(pixels).all():raise ValueError(i)
                out=look.finish(pixels,control(section,i/24),w,h)
                temp=output/('.%05d.tmp.png'%i)
                Image.fromarray(out).save(temp,compress_level=2)
                temp.replace(output/('%05d.png'%i))
                path.unlink()
            if p.wait():raise RuntimeError('incomplete trace')
        except BaseException:
            if p.poll() is None:p.terminate()
            p.wait()
            raise

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('scene',choices=['wall','giza','paris'])
    p.add_argument('out',type=Path)
    p.add_argument('frames',nargs='+')
    p.add_argument('--width',type=int,default=1920)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--shutter',type=float,default=150)
    p.add_argument('--samples',type=int,default=None)
    p.add_argument('--extend',action='store_true',help='include exposures outside the final edit and its handles')
    a=p.parse_args()
    values=[i for spec in a.frames for i in (range(*map(int,spec.split(':'))) if ':' in spec else [int(spec)])]
    if not a.extend:
        from heart.ranges import LIMITS
        start,end=LIMITS[a.scene]
        trimmed=[i for i in values if start<=i<end]
        if len(trimmed)<len(values):
            print('Trimmed',len(values)-len(trimmed),'unused exposures outside',start,end-1)
        values=trimmed
    trace(a.scene,values,a.out,a.width,a.samples,a.threads,a.shutter)
