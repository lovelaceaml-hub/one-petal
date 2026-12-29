"""Bake the approaching roof and trees on the original Journey clock."""
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import json

import av
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d, distance_transform_edt
from vegas import path
from recut import timing
from spec import CHURCH_ENTRANCE

if __package__:
    from .door import START, STOP, W, H, HEADER
else:
    from door import START, STOP, W, H, HEADER

cv2.setNumThreads(1)
EX, EY = CHURCH_ENTRANCE
X = np.arange(W, dtype='f4') + .5
TOP, BOTTOM = 290, 770
Y = np.arange(TOP, BOTTOM, dtype='f4')[:, None] + .5
FILES = Path(path.__file__).resolve().parent / 'data'
# From the modeled front wall, relative to the doorway.
WALL = 2.715
LEFT, RIGHT, HEIGHT, DEPTH = -17.37, 26.83, 6.61, 32.60


def ease(t, a, b):
    u = np.clip((t-a)/(b-a), 0., 1.)
    return u*u*(3.-2.*u)


class Camera:
    def __init__(self, i):
        cam = path.cam(timing.source(i-720.)/24.)
        basis = np.stack(path.basis(cam))
        self.pos = cam['pos']
        self.f = 960./np.tan(np.radians(cam['hfov']*.5))
        self.cx = 960.+W*cam.get('sx', 0.)
        self.cy = 540.+H*cam['s']
        self.world = basis
        self.origin = np.array([EX, EY, 0.]) - self.pos
        r, u, f = basis
        self.level = self.cy + ((X-self.cx)*r[2]+self.f*f[2])/u[2]

    def project(self, p):
        u, v, z = ((np.asarray(p)+self.origin) @ self.world.T).T
        return np.column_stack([self.cx+self.f*u/z, self.cy-self.f*v/z])

    def survey(self, xyz):
        p = (xyz-self.pos.astype('f4')) @ self.world.astype('f4').T
        u, v, z = p[p[:, 2]>30.].T
        x = np.int32(np.round(self.cx+self.f*u/z-.5))
        y = self.cy-self.f*v/z
        m = (x>=0)&(x<W)&(y>320)&(y<755)
        ridges = np.full(W, 800, np.float32)
        np.minimum.at(ridges, x[m], y[m])
        # A survey sample covers roughly half a metre at the site.
        span = np.clip(round(self.f*.72/(np.linalg.norm(self.origin)+70)), 2, 12)
        ridges = cv2.erode(ridges, np.ones((span*2+1, 1), 'u1')).ravel()
        return gaussian_filter1d(ridges, 1.4)

    def controls(self):
        p = self.project([[0, WALL, HEIGHT], [LEFT, WALL, HEIGHT],
                          [RIGHT, WALL, HEIGHT], [0, WALL+DEPTH, HEIGHT],
                          [0, 0, 1.57], [-4.8, 0, 1.35], [4.8, 0, 1.35]])
        return dict(zip(('roof','roof_left','roof_right','ridge','door',
                         'west_door','east_door'), p.round(4).tolist()))


def cuboid(x, y, z, w, d, h):
    return np.array([(x+u*w, y+v*d, z+a*h) for u in (-.5,.5)
                     for v in (-.5,.5) for a in (0.,1.)])


def forms(data):
    """Simplified physical envelope using the existing set dimensions."""
    parts = [cuboid((LEFT+RIGHT)*.5, WALL+DEPTH*.5, -.30,
                    RIGHT-LEFT, DEPTH, HEIGHT+.30),
             cuboid(0, WALL*.5, .10, 7.13, WALL, 5.14),
             cuboid(0, WALL*.5, .10, 15.6, WALL, 3.46)]
    # Use the 11 measured rooftop unit positions from the site model.
    with np.load(data / 'map_to_plan.npz', allow_pickle=False) as xf:
        a, b = xf['R'], xf['t']
    for k,(u,v) in enumerate(((292,318), (735,323), (1148,330), (478,402),
                              (764,478), (1110,480), (255,550), (284,750),
                              (544,797), (727,757), (1077,762))):
        x,y = a @ [u/26-34, 24-v/26]+b-[EX,EY]
        deck = 5.58+.52*(1.-abs(y-WALL-DEPTH*.5)/(DEPTH*.5-.28))
        w,d,h = (1.4,1.,1.1) if k in (3,8) else (2.6,1.75,1.55)
        parts.append(cuboid(x,y,deck,w,d,h))
        parts.append(cuboid(x+(-1 if k%3==0 else 1)*(w*.5-.55),y,deck+h,.83,.83,.10))
    return np.asarray(parts)


def relief(data):
    with np.load(data / 'lidar_half_metre.npz',allow_pickle=False) as z:
        t = z['top'][888:1672,888:1672].astype('f4')*.01
    # Fill isolated missing returns using nearest valid surveys.
    holes = t < -300
    idx = distance_transform_edt(holes, return_distances=False, return_indices=True)
    t = cv2.medianBlur(t[tuple(idx)],3)
    y,x = np.mgrid[:t.shape[0],:t.shape[1]].astype('f4')
    x = x*.5-196+.25
    y = 196-y*.5-.25
    keep = ((x*x+y*y)<192**2)&(t<27)&(t>-6)
    return np.column_stack((x[keep],y[keep],t[keep])).astype('f4')


def building(cam, blocks, i):
    m = np.zeros((H,W),'u1')
    for p in cam.project(blocks.reshape(-1,3)).reshape(-1,8,2):
        q = cv2.convexHull(np.int32(np.rint((p-.5)*256)))
        cv2.fillConvexPoly(m, q, 255, cv2.LINE_AA, 8)
    radius = float(np.interp(i,[2133,2190,2205,2225,2234,2243],
                               [.72,.94,1.06,1.3,1.12,.87]))
    # The recut softens the facade below the projected high point. A
    # subpixel translation matches its graded midpoint without frame jitter.
    shift = float(np.interp(i,[2133,2196,2218,2225,2229,2232,2237,2243],
                              [0.,0.,.62,1.7,2.85,2.6,2.05,1.9]))
    if shift:
        m = cv2.warpAffine(m, np.float32([[1,0,0],[0,1,shift]]),(W,H))
    return cv2.GaussianBlur(m,(0,0),radius)


def frames(movie):
    with av.open(str(movie)) as clip:
        stream = clip.streams.video[0]
        stream.codec_context.thread_count = 1
        clip.seek(int((START-1)/(24*stream.time_base)),stream=stream)
        next_i = START
        for frame in clip.decode(stream):
            t = frame.pts*stream.time_base*24
            if t<START:
                continue
            if t>=STOP:
                break
            if t!=next_i or (frame.width,frame.height)!=(W,H):
                raise ValueError(('Wrong picture or timing',next_i,t))
            yield next_i,frame.reformat(format='bgr24',src_colorspace='ITU709').to_ndarray()
            next_i += 1
        if next_i!=STOP:
            raise ValueError('Incomplete approach')


def _write(z,name,b):
    key = ZipInfo(name,(2026,12,29,0,0,0))
    key.compress_type = ZIP_DEFLATED
    key.external_attr = 0o100600 << 16
    z.writestr(key,b)


def store(z,i,name,m):
    row = np.flatnonzero(np.max(m,axis=1)>0)
    end = np.flatnonzero(np.min(m,axis=1)<255) if name=='town' else row
    lo, hi = int(row[0]), int(end[-1])+1
    b = HEADER.pack(lo, hi-lo)+m[lo:hi].tobytes()
    _write(z,f'{i}/{name}.a8',b)


def tree_alpha(i,cam,bgr,survey,house):
    """Read the foliage against the warm sky while keeping distant hills clear."""
    # Prior to arrival the lettering sits just past the local set. Use the
    # surveyed upper profile and fall off into distance at the sides.
    distance = np.interp(i,[2133,2170,2180,2192,2202,2211],
                            [159.,165.,151.,131.,92.,40.])
    y0 = cam.level+distance
    prior = np.minimum(survey,y0)
    weight = np.float32(ease(i,2154,2189))
    line = y0+(prior-y0)*weight
    width = np.float32(np.interp(i,[2133,2178,2198,2208],[22.,16.,8.,6.]))
    ground = ease(Y-line[None,:],-width,width).astype('f4')
    if i>=2190:
        px = bgr[TOP:BOTTOM].astype('f4')
        b,g,r = cv2.split(px)
        # Blue-gray roofs and dark leaves cross a warm ridge. A smooth
        # late blue sky should not be mistaken for wall material.
        cool = ease(b-r,9.,37.)*(1.-ease(b,151.,193.))
        lum = .82*r+.18*g-22.*cool
        near = np.float32(ease(i,2204,2219))
        # Local endpoint colors recover gaps inside palm fronds and crowns.
        low = cv2.erode(lum,np.ones((7,7),'u1'))
        high = cv2.dilate(lum,np.ones((11,11),'u1'))
        lo = np.clip(low,27.,71.)
        hi = np.clip(high,125.+27.*near,165.+31.*near)
        cl = np.clip((hi-lum)/(hi-lo),0.,1.)
        leaves = ease(cl,.075,.86)
        dark = 1.-ease(lum,37.,80.)
        wide = cv2.morphologyEx(dark,cv2.MORPH_OPEN,np.ones((3,3),'u1'))
        group = cv2.boxFilter(wide,-1,(17,9))
        min_y = cam.level + np.interp(i,[2190,2196,2202,2206,2209,2214,2220,2228,2234],
                                        [99.,61.,16.,-3.,-11.,-49.,-110.,-163.,-300.])
        softened = ease(Y-min_y[None,:],-10.,7.)
        dark_edge = softened*dark*ease(group,.18,.46)
        # Only allow strong leaf groups before the ridge meets the sky.
        early = np.maximum(ground,dark_edge*np.float32(ease(i,2190,2205)))
        # Palm crowns are visible against the ridge, but distant street
        # lights should not make dozens of isolated flecks in a letter.
        spread = float(np.interp(i,[2190,2201,2208,2212],[6.,4.,1.3,.55]))
        smooth = cv2.GaussianBlur(early,(0,0),spread)
        early = early*.26 + smooth*.74
        crisp = leaves*softened
        # Bright windows below the skyline belong to the buildings.
        base_y = np.interp(i,[2190,2202,2208,2211,2215,2219,2225,2230],
                             [594.,565.,549.,539.,544.,562.,598.,682.])
        ground_y = base_y+(cam.level-cam.level[960])*.78
        block = ease(Y-ground_y[None,:],-8.,8.)
        inside = cv2.boxFilter(np.float32(crisp),-1,(23,19))
        body = cv2.dilate(ease(inside,.78,.94),np.ones((4,1),'u1'))
        # Extend very dense silhouettes downward while retaining the gaps
        # between leaves and the hills seen through tree crowns.
        solid = np.maximum.accumulate(body,axis=0)
        solid = np.roll(solid,6,axis=0)
        solid[:6] = 0.
        # Narrow lit poles can be brighter than the sky behind the block.
        # Require a vertical run of light with a dark field on both sides.
        column = cv2.morphologyEx(lum,cv2.MORPH_OPEN,np.ones((11,1),'u1'))
        surround = cv2.morphologyEx(column,cv2.MORPH_OPEN,np.ones((1,16),'u1'))
        local = cv2.boxFilter(np.float32(crisp),-1,(37,11))
        poles = ease(column-surround,11.,36.)*ease(local,.31,.69)
        poles = cv2.dilate(poles,np.ones((4,5),'u1'))
        poles = cv2.GaussianBlur(poles,(0,0),.74)
        late = np.maximum.reduce([crisp,solid,block,poles])
        k = np.float32(ease(i,2204,2212))
        ground = early+(late-early)*k
        # Once the solid facade fills a column, let only the fine leaves
        # and tree trunks rise above it. Keep the real wall edge at half tone.
        if i>=2222:
            y_wall = np.argmax(house>=128,axis=0).astype('f4')+.5
            bank = ease(y_wall,200.,400.) * ease(i,2222,2228)
            lock = np.float32(ease(i,2228,2232))
            stems = 1.-ease(lum,45.,112.)
            leaf = np.maximum(stems,ground * ease(130.-lum,35.,73.))
            # Preserve roofs and lampposts near the face. The tree line has
            # almost cleared the frame when only the parapet's edge remains.
            near_wall = 1.-ease(y_wall[None,:]-Y,1.,5.)
            pale = ease(b-r,14.,40.)*(1.-ease(b,161.,188.))
            context = cv2.boxFilter(np.float32(crisp),-1,(21,7))
            keep = np.maximum(poles,pale*ease(context,.45,.79))
            ground = np.maximum(ground,pale*ease(context,.15,.8))
            leaf = np.maximum(leaf,keep*(1.-ease(i,2225.,2228.)))
            ground += (leaf-ground)*near_wall*bank[None,:]
            ground *= 1.-lock*bank[None,:]
    norm = np.uint8(np.clip(np.rint(ground*255.),0,255))
    result = np.zeros((H,W),'u1')
    result[TOP:BOTTOM] = cv2.GaussianBlur(norm,(0,0),.58)
    result[BOTTOM:] = 255
    return np.maximum(house,result)


def build(args):
    blocks = forms(args.data)
    xyz = relief(args.data)
    times = {}
    with ZipFile(args.output,'x',compression=ZIP_DEFLATED) as out:
        for i,p in frames(args.master):
            cam = Camera(i)
            z = cam.survey(xyz) if i<2214 else np.full(W,790.,'f4')
            house = building(cam,blocks,i)
            town = tree_alpha(i,cam,p,z,house)
            info = cam.controls()
            info['trees'] = [960.,float(np.median(np.argmax(town[:,930:990]>127,axis=0)))]
            times[i] = info
            store(out,i,'church',house)
            store(out,i,'town',town)
        _write(out,'anchors.json',json.dumps(times,separators=(',',':')).encode('ascii'))
    with ZipFile(args.output) as z:
        if z.testzip() is not None or len(z.namelist())!=2*(STOP-START)+1:
            raise ValueError('Incomplete archive')
    print('Frames',len(times),'bytes',args.output.stat().st_size)


if __name__=='__main__':
    cmd = ArgumentParser(description=__doc__)
    cmd.add_argument('master',type=Path)
    cmd.add_argument('output',type=Path)
    cmd.add_argument('--data',type=Path,default=FILES)
    build(cmd.parse_args())
