"""Convert the CC BY bronze scan and CC0 architectural mesh into a lit-distance model.

Sources, licensing and adaptation notes are in the adjacent README.
Local units are metres. Z is vertical, the statue looks towards -Y.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess

import numpy as np

HERE = Path(__file__).resolve().parent
EMBREE = HERE.parents[1]/'world/ext/embree'
BRONZE = (
    'https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/'
    '000-057/5b9aa58d51624f01b9009b52379bf18a.glb',
    'e9c789977604980d410e30b95e02208ca6e46d053f44bc0f5c5030877eaa5fe8',
)
BASE = (
    'https://immersivemap.dev/api/models/files/'
    'b11f62cbf217c5d5297126365f7b325d0d2c7f8540bf3b900edaa6d5a2e082ae.glb',
    'b11f62cbf217c5d5297126365f7b325d0d2c7f8540bf3b900edaa6d5a2e082ae',
)
COPPER, GOLD, GRANITE, LIMESTONE, FORT, IRON, WINDOW, ROOF, DARK = range(9)
TAU = 2*np.pi


def geometry(path, ref):
    """The two known GLB files have contiguous, uncompressed triangle streams."""
    url, digest = ref
    if not path.exists():
        import requests
        with requests.get(url, stream=True, timeout=100) as response:
            if response.status_code != 200:
                raise OSError(f'Download of {path.name} failed with HTTP {response.status_code}')
            data = response.raw.read(20_000_000, decode_content=True)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('The downloaded model did not match the expected digest')
        path.write_bytes(data)
    b = path.read_bytes()
    if hashlib.sha256(b).hexdigest() != digest:
        raise ValueError('Model checksum mismatch')
    pos = 20+int.from_bytes(b[12:16], 'little')
    doc = json.loads(b[20:pos])

    def array(index):
        a = doc['accessors'][index]
        buf = doc['bufferViews'][a['bufferView']]
        offset = pos+8+buf.get('byteOffset', 0)+a.get('byteOffset', 0)
        t = {5123:'<u2', 5125:'<u4', 5126:'<f4'}[a['componentType']]
        n = a['count']*{'SCALAR':1, 'VEC3':3}[a['type']]
        return np.frombuffer(b, t, n, offset).reshape(-1, 3)

    for mesh in doc['meshes']:
        for p in mesh['primitives']:
            v = array(p['attributes']['POSITION']).astype('f8')
            f = (array(p['indices']) if 'indices' in p else
                 np.arange(len(v)).reshape(-1, 3))
            yield v, f.astype('i4'), p['material']


def normal(v):
    return v/np.maximum(1.e-12, np.linalg.norm(v, axis=-1, keepdims=True))


def ramp(x, a, b):
    t = np.clip((x-a)/(b-a), 0., 1.)
    return t*t*(3.-2.*t)


class Sculpture:
    def __init__(self):
        self.nv = 0
        self.v, self.f, self.m, self.n = [], [], [], []

    def part(self, v, f, mat, faceted=False):
        v, f = np.asarray(v, 'f4'), np.asarray(f, 'i4')
        if not len(f):
            return
        a, b, c = v[f].transpose(1, 0, 2)
        cross = np.cross(b-a, c-a)
        take = np.linalg.norm(cross, axis=1) > 1.e-7
        f, cross = f[take], cross[take]
        indices = np.unique(f)
        ix = np.full(len(v), -1, 'i4')
        ix[indices] = np.arange(len(indices))
        v, f = v[indices], ix[f]
        if faceted:
            v = v[f].reshape(-1, 3)
            f = np.arange(len(v), dtype='i4').reshape(-1, 3)
            n = np.repeat(normal(cross), 3, axis=0)
        else:
            # Shared positions carry area-weighted normals, even at the seams
            # of the discarded scan texture. Separate architectural panels keep
            # their creases and edges.
            n = np.column_stack([
                np.bincount(f.ravel(), weights=w.repeat(3), minlength=len(v))
                for w in cross.T
            ])
            bad = np.linalg.norm(n, axis=1) < 1.e-10
            if np.any(bad):
                last = np.zeros_like(n)
                last[f[:, 0]] = cross
                last[f[:, 1]] = cross
                last[f[:, 2]] = cross
                n[bad] = last[bad]
            n = normal(n)
            # A few slivers at creases in the scan are almost folded back on
            # themselves. They need a sharp edge instead of an inward normal.
            sharp = (np.sum(cross*n[f].mean(1),axis=1) <= 0.)
            if sharp.any():
                faces = f[sharp]
                f[sharp] = len(v)+np.arange(faces.size).reshape(-1,3)
                v = np.concatenate((v,v[faces.ravel()]))
                n = np.concatenate((n,np.repeat(normal(cross[sharp]),3,axis=0)))
                used, indices = np.unique(f,return_inverse=True)
                v,n = v[used],n[used]
                f = indices.reshape(-1,3).astype('i4')
        self.v.append(v)
        self.f.append(f+self.nv)
        self.n.append(n.astype('f4'))
        self.m.append(np.full(len(f), mat, 'u1') if np.isscalar(mat) else mat[take])
        self.nv += len(v)

    def patch(self, points, mat, loop=False, flat=False):
        p = np.asarray(points)
        idx = np.arange(len(p)*p.shape[1]).reshape(p.shape[:2])
        if loop:
            idx = np.concatenate([idx, idx[:, :1]], axis=1)
        a, b, c, d = [x.ravel() for x in
                      (idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1])]
        self.part(p.reshape(-1, 3), np.r_[np.c_[a,b,c], np.c_[c,d,a]], mat, flat)

    def lathe(self, center, profile, mat, steps=48):
        a = np.arange(steps)*TAU/steps
        z, r = np.asarray(profile).T
        p = np.stack([r[:, None]*np.cos(a), r[:, None]*np.sin(a),
                      z[:, None]+a*0], axis=-1)
        self.patch(p+np.array([*center, 0]), mat, True)

    def bar(self, path, radius, mat, sides=7):
        path = np.asarray(path)
        a = np.arange(sides)*TAU/sides
        t = normal(np.gradient(path, axis=0))
        # Short runs only. Choose one transverse reference for the full bend.
        pole = np.eye(3)[np.argmin(np.abs(t).max(0))]
        u = normal(np.cross(t, pole))
        w = np.cross(t, u)
        self.patch(path[:, None]+(u[:, None]*np.cos(a)[None, :, None]+
                                  w[:, None]*np.sin(a)[None, :, None])
                   *np.broadcast_to(radius, len(path))[:, None, None], mat, True)

    def closed(self):
        return (np.ascontiguousarray(np.concatenate(q))
                for q in (self.v, self.f, self.m, self.n))


def figure(out, file):
    parts = list(geometry(file, BRONZE))
    v = np.vstack([p[0] for p in parts])
    offsets = np.cumsum([0]+[len(p[0]) for p in parts])
    f = np.vstack([p[1]+offsets[i] for i, p in enumerate(parts)])
    v, inverse = np.unique(v, axis=0, return_inverse=True)
    f = inverse.ravel()[f].astype('i4')
    # The accessory is a scale bronze. Use its original Z-up coordinates,
    # set the standing foot at the origin, and cut below the torch gallery.
    v = (v-[4.777272, -.996389, .697])*3.79
    z = v[:, 2]
    keep = (np.max(z[f], axis=1) <= 42.54) & (np.min(z[f], axis=1) > -.38)
    # Tuck the scan's bottom edge into the bronze skirt surrounding the foot.
    v[:, :2] *= (1.-.021*ramp(-z, .035, .26))[:, None]
    import detail
    v,f = detail.shape(v,f[keep])
    out.part(v, f, COPPER)
    detail.inscription(out)


def architecture(out, file):
    # The source is Y up, X east. Rotate the front normal onto -Y.
    a = np.radians(33.05)
    rot = np.array([[np.cos(a), -np.sin(a), 0.], [np.sin(a), np.cos(a), 0.], [0.,0.,1.]])
    remap = [IRON, WINDOW, None, None, GRANITE, DARK, None, LIMESTONE, GRANITE,
             None, ROOF, GRANITE, IRON, LIMESTONE, LIMESTONE]
    for v, f, index in geometry(file, BASE):
        if remap[index] is None:
            continue
        v = (v[:, [0,2,1]]*[1,-1,1]-[1.35,-1.2,46.9]) @ rot
        if index not in (0,7,8):
            # Keep the lower terraces and stair runs, remove the coarse block
            # representing the pedestal and its other fittings.
            f = f[v[f,2].max(axis=1)<-28.09]
        m = np.full(len(f), remap[index], 'u1')
        z = v[f, 2].mean(axis=1)
        if index in (4, 11):
            m[z < -36.6] = FORT
        out.part(v, f, m, faceted=True)

    import stone
    stone.pedestal(out)
    # The copper rolls over the plinth with a drip edge. Align it with the
    # canted masonry below and let the scan intersect the upper surface.
    perimeter = np.array([[1,-.916], [1,.916], [.916,1], [-.916,1],
                          [-1,.916], [-1,-.916], [-.916,-1], [.916,-1]])
    profiles = [(-1.25,6.43), (-1.13,6.56), (-1.01,6.56), (-.26,6.48),
                (-.12,6.48), (-.065,6.36), (-.04,6.20), (-.04,5.70)]
    outer = [np.c_[perimeter*np.array([r, r+.165]), np.full(8,z)]
             for z,r in profiles]
    out.patch(outer, DARK, True, True)


def crown(out):
    """Twenty-five dark panes in the raised band just below the seven rays."""
    def arc(t, height, depth):
        c = np.cos(t)
        return np.stack([1.27+(2.18+depth)*np.sin(t),
                         -.93-(1.76+depth)*c,
                         33.31+1.02*c+height-.085*np.sin(t)], axis=-1)
    theta = np.linspace(-1.30, 1.30, 101)
    out.patch([arc(theta, z, d) for z,d in
               [(-.47,-.28), (-.39,.02), (-.36,.09), (-.30,.04),
                (.16,.04), (.19,.12), (.24,.10), (.25,-.24)]], COPPER)
    for i in range(25):
        t = (i-12)*.104
        tx = np.linspace(t-.037, t+.037, 5)
        out.patch([arc(tx, -.288, .052),
                   arc(tx, .067+.063*np.sqrt(np.maximum(0.,1-((tx-t)/.037)**2)), .052)],
                  WINDOW)
        out.bar([arc(t+.052, -.32, .065), arc(t+.052, .181, .065)], .019, DARK, 6)


def flame(out, center):
    """The modern hammered gold shell has a broad bowl and two curled tips."""
    a = np.arange(66)[None,:]*TAU/66
    for profile in (
        [(43.69, .00, .00, .36), (43.79, .01, .00, .54), (43.94,.01,.01,.73),
         (44.12,.04,.04,.88), (44.36,.06,.09,.92), (44.56,.07,.10,.86),
         (44.78,.05,.14,.71), (44.97,.00,.14,.52), (45.15,-.07,.13,.35),
         (45.32,-.12,.14,.20), (45.48,-.13,.17,.126), (45.58,-.19,.18,.05),
         (45.65,-.25,.18,.001)],
        [(43.98,-.20,-.10,.51), (44.22,-.40,-.13,.63),
         (44.45,-.64,-.13,.56), (44.7,-.87,-.12,.45),
         (44.95,-1.12,-.1,.36), (45.09,-1.28,-.08,.32),
         (45.28,-1.50,-.05,.24), (45.46,-1.69,-.02,.18),
         (45.63,-1.78,.01,.14), (45.78,-1.80,.04,.087),
         (45.87,-1.82,.06,.064), (46.0,-1.87,.08,.001)],
        [(44.00,.10,.07,.39),(44.23,.15,.22,.59),(44.43,.12,.4,.48),
         (44.67,.07,.56,.37),(44.95,-.02,.64,.32),(45.16,-.08,.64,.185),
         (45.35,-.16,.71,.105),(45.49,-.29,.72,.002)]):
        z, x, y, r = np.asarray(profile).T[:, :, None]
        phase = 7*a-5*(z-43.8)
        radius = r*(1+.106*np.sin(phase)+.033*np.sin(phase*2+1.1))
        # A slight tilt on each ring keeps the ribs flowing into the tips.
        points = np.stack([center[0]+x+radius*np.cos(a), center[1]+y+radius*np.sin(a),
                           z+.075*r*np.sin(a*3+2*z)*(z<45.97)], axis=-1)
        out.patch(points, GOLD, True)


def torch(out):
    center = np.array([-3.46,-6.31])
    out.lathe(center, [(42.30,.68), (42.37,.84), (42.42,1.04), (42.49,1.37),
                       (42.55,1.61), (42.64,1.61), (42.68,1.67), (42.73,1.67),
                       (42.75,1.51), (42.75,.74), (42.93,.59), (43.43,.57),
                       (43.49,.59), (43.52,.65), (43.60,.65), (43.61,.58),
                       (43.70,.55), (43.73,.49), (43.73,.001)], COPPER, 84)
    out.lathe(center, [(42.54,1.64), (42.59,1.66), (42.615,1.61)], DARK, 84)
    out.lathe(center, [(43.77,1.414), (43.79,1.448), (43.815,1.427),
                       (43.818,1.39), (43.78,1.38), (43.77,1.414)], COPPER, 84)

    def radial(a, r, z):
        return np.stack([center[0]+r*np.cos(a),center[1]+r*np.sin(a),
                         np.broadcast_to(z, np.shape(a))], axis=-1)
    for i in range(18):
        t = i*TAU/18
        s = np.linspace(-1,1,10)
        u = np.sqrt(1-s*s)
        h = t+s*TAU/36
        out.bar(radial(h, 1.55-.05*u, 42.76+.57*u),.048, COPPER, 6)
        out.bar([radial(t,1.54,42.7), radial(t,1.55,43.09),
                 radial(t,1.49,43.21)], [.072,.047,.019], COPPER, 7)
        out.bar([radial(t,1.12,42.7), radial(t,1.10,43.17),
                 radial(t,1.38,43.34), radial(t,1.49,43.36)],
                [.043,.053,.085,.078], DARK, 6)
        if i%2 == 0:
            out.bar([radial(t,1.41,42.72), radial(t,1.41,43.80)], .023, COPPER, 6)
    flame(out,center)


def visibility(work, v, f, n, samples):
    lib = work/'visibility.so'
    cpp = HERE/'visibility.cpp'
    if not lib.is_file() or lib.stat().st_mtime < cpp.stat().st_mtime:
        subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',
                        '-I'+str(EMBREE/'include'), str(cpp),
                        '-L'+str(EMBREE/'lib'),'-lembree4','-ltbb',
                        '-Wl,-rpath,'+str(EMBREE/'lib'), '-o',str(lib)], check=True)
    fn = ctypes.CDLL(str(lib)).bake
    fn.argtypes = [ctypes.c_int]*3+[ctypes.c_void_p]*4
    fn.restype = ctypes.c_int
    light = np.empty(len(v), 'u1')
    err = fn(len(v),len(f),samples, v.ctypes.data,f.ctypes.data,n.ctypes.data,light.ctypes.data)
    if err:
        raise RuntimeError('Visibility pass failed, code '+str(err))
    return light


def uplight(work,v,f,n,m,ao):
    fn = ctypes.CDLL(str(work/'visibility.so')).flood
    fn.argtypes = [ctypes.c_int]*2+[ctypes.c_void_p]*4
    fn.restype = ctypes.c_int
    raw = np.empty(len(v), 'f4')
    if fn(len(v),len(f),v.ctypes.data,f.ctypes.data,n.ctypes.data,raw.ctypes.data):
        raise RuntimeError('Uplight pass failed')
    # Some broad, flat stones extend under a light shield. Blend their direct
    # samples on the actual panel so interpolation cannot create large wedges.
    arch = f[np.isin(m,[GRANITE, LIMESTONE, FORT, ROOF, IRON, WINDOW])]
    raw[arch] = .29*raw[arch]+.71*raw[arch].mean(axis=1,keepdims=True)
    raw *= .88+.12*ao/255.
    # Expose for the sunward cheek and preserve a shoulder in the highlights.
    return np.uint8(np.clip(np.round(255.*(1.-np.exp(-.79*raw))),0.,255.))


def soften(v, f, m, ao):
    # A corner under a lip can be fully hidden. A second nearby point on the
    # same block catches the sky. Keep the corner from darkening an entire wall.
    mask = np.isin(m, [GRANITE, LIMESTONE, FORT, ROOF, IRON, WINDOW])
    a = f[mask]
    span = np.linalg.norm(np.ptp(v[a], axis=1), axis=1)
    strength = .58*ramp(span,.24,2.22)[:,None]
    x = ao[a].astype('f4')/255.
    val = (.28+.72*x)*(1-strength) + .77*strength
    ao[a] = np.uint8(np.round(255.*val))
    # Reduce isolated ray noise without taking light across the silhouette.
    idx = f[m==COPPER].ravel()
    if len(idx):
        adj = np.roll(f[m==COPPER],1,axis=1).ravel()
        total = np.bincount(idx,weights=ao[adj],minlength=len(ao))
        weight = np.bincount(idx,minlength=len(ao))
        ao = np.uint8(np.round((ao.astype('f4')*9.+total)/(9.+weight)))
    return ao


def grain(v):
    """Object-space markings to keep the small colour variations fixed."""
    x,y,z = v.T
    return (.62*np.sin(4.3*x-1.76*y+1.63*z+1.49*np.sin(3.18*y)) +
            .41*np.cos(6.7*x+6.02*y-.81*z-1.5*np.sin(1.92*x+2.67*y)) +
            .36*np.sin(12.78*y+14.06*x-1.71*z+np.sin(4.17*y)))


def weather(v, f, m, n, ao):
    material = np.zeros(len(v), 'u1')
    material[f.ravel()] = np.repeat(m, 3)
    x,y,z = v.T
    tint = np.full((len(v), 3), 200., 'f4')
    copper = np.isin(material, [COPPER, DARK])
    haze = grain(v*.47)
    streak = grain(v*np.float32([1.51,1.51,.46]))
    mottling = grain(v*2.7)
    # Rain darkens the vertical strips left below the edges of the sheets.
    # Finer light flecks follow the upward facets catching the sky.
    vertical = 1-n[:,2]**2
    water = np.clip(.8*streak+.19*haze-.24,0,1)*vertical
    light = 5*haze+4.8*mottling-14.*water + 7.*n[:,2]
    tint[copper] += (light[:,None] + haze[:,None]*[13,3,-1.5]
                     - water[:,None]*[6,2,0])[copper]
    # The bronze touch points in the shadowed folds show through the patina.
    oxidized = np.clip((ao.astype('f4')-45)/200,0.,1.)
    tint[copper] += ((1.-oxidized[copper,None])*[6,-4,-7])
    # Copper plate stays visible as a unified shell at a distance. Irregular
    # vertical seams break only the larger folds, away from the face and hands.
    zone = copper & (z>1.1) & (z<26) & (np.abs(x)<5.2)
    az = (np.arctan2(y,x)+np.pi)*(16/TAU)
    row = z/1.66+.035*haze
    joint = np.abs(row-np.round(row))
    edge = az+(np.floor(row)%2)*.5+.009*streak
    seams = np.exp(-np.square(joint/.026))+np.exp(-np.square((edge-np.round(edge))/.024))
    tint[zone] -= (seams[zone,None]*7.)
    stone = np.isin(material, [GRANITE, LIMESTONE, FORT, ROOF])
    q = v[f].mean(axis=1)
    # Each stone consists of several stepped triangles. Reuse the course colour
    # at boundaries, and retain a little local variation on the long stretches.
    mottled = grain(q*.32)+.5*grain(q*.19)
    contrast = np.where(m==FORT, 9., 4.)
    facet = np.zeros(len(v), 'f4')
    facet[f.ravel()] = np.repeat(mottled*contrast, 3)
    tint[stone] += (facet[:,None]+haze[:,None]*[4,3,2])[stone]
    import detail
    tint -= detail.face_patina(v)[:,None]*54.
    return np.uint8(np.clip(np.round(tint), 0, 255))


def build(work, output, samples):
    work.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    out = Sculpture()
    architecture(out, work/'imap.glb')
    figure(out, work/'5b9a.glb')
    crown(out)
    torch(out)
    v, f, m, n = out.closed()
    print('Vertices and triangles',len(v),len(f),flush=True)
    assert np.isfinite(v).all() and np.isfinite(n).all()
    assert np.allclose(np.linalg.norm(n,axis=1), 1., atol=.002)
    assert v[:,2].max()==46 and f.min()==0 and f.max()==len(v)-1
    ao = visibility(work, v, f, n, samples)
    ao = soften(v, f, m, ao)
    tint = weather(v, f, m, n, ao)
    lamp = uplight(work, v, f, n, m, ao)
    print('Bounds', v.min(0),v.max(0),flush=True)
    print('Material counts', np.bincount(m), flush=True)
    print('Visibility percentiles', np.percentile(ao,[5,25,50,75,95]),flush=True)
    temp = output.with_suffix('.tmp.npz')
    np.savez_compressed(temp,v=v,f=f,m=m,n=n,ao=ao,tint=tint,lamp=lamp)
    temp.replace(output)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--work', type=Path,
                        default=Path(os.environ.get('ONE_PETAL_WORK','.'))/'liberty')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--samples',type=int,default=128)
    args=parser.parse_args()
    build(args.work, args.output or args.work/'liberty.npz',args.samples)
