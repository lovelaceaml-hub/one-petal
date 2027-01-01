"""3D lettering for the 24 fps plates. Geometry comes from the Blender alphabet.

The input is the same area as the movie. Positive Y is up on the type block,
but API locations describe pixels down the screen. Blur and depth tests operate
on premultiplied layers. The base photograph is never sampled by the shader.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from math import atan2, cos, exp, pi, radians, sin
from pathlib import Path

os.environ.setdefault('LP_NUM_THREADS', '1')
import cv2
import moderngl as gl
import numpy as np
from glyphs.layout import Letters

cv2.setNumThreads(1)
W, H = 1920, 1080

# Face at cap, face at baseline, side, returned glint. sRGB paint swatches.
PAINT = {
    'silk':       ('fff9e9','f7d0bb','854446','ffdec3'),
    'cloud':      ('fffef9','fbdfc6','694953','fff0de'),
    'chalk':      ('fff7e4','f9e0b2','81512e','fff4e6'),
    'oxblood':    ('502633','321830','37162d','ed996a'),
    'lilac':      ('794258','381f39','311931','ffc9a3'),
    'timber':     ('3b4641','1f2927','111b1a','ffca83'),
    'iron':       ('324557','172535','0f172b','f5b979'),
    'dune':       ('895338','4b211d','4b2929','ffcf7f'),
    'lowtide':    ('ba8055','4d292e','592827','ffce8a'),
    'coffee':     ('764638','412429','281628','ffa56c'),
    'frost':      ('f9ffff','9db7e3','314777','fbe5ce'),
    'marquee':    ('fff5d7','f4a35a','672c2f','ffca78'),
    'late':       ('ffc998','c4674e','7b3556','ffebbc'),
    'dawn':       ('fff8dc','f9b989','ad6c5d','ffdbad'),
    'moon':       ('fffaf1','b5c5f1','435877','c5daff'),
    'starlight':  ('fff6dd','e1b9c7','775881','ffdfb3'),
    'aster':      ('fff8e7','efc9a0','7f5168','ffe5c5'),
}

VERTEX = """
#version 330
uniform mat3 basis;
uniform vec3 position;
uniform vec3 dims;
uniform vec2 uv;
uniform float focal;
in vec3 a_position;
in vec3 a_normal;
in float a_face;
out vec3 N;
out vec3 P;
out vec2 tex;
flat out float face;
void main() {
    vec3 loc = a_position - vec3(uv.x,0.50,0.0);
    vec3 xyz = position+basis*(loc*dims);
    float w = 1.-xyz.z/focal;
    gl_Position = vec4(xyz.x/960.,xyz.y/540., -xyz.z/(focal*2.3), w);
    N = basis*(a_normal * (dims.y/dims));
    P = xyz;
    tex = vec2(uv.y+loc.x,a_position.y);
    face = a_face;
}
"""
FRAGMENT = """
#version 330
in vec3 N;
in vec3 P;
in vec2 tex;
flat in float face;
uniform vec3 top;
uniform vec3 toe;
uniform vec3 wall;
uniform vec3 shine;
uniform float focal;
uniform vec4 lamp;
uniform float opacity;
uniform float lineWidth;
out vec4 color;

float spot(float d,float r) { return exp(-d*d/(r*r)); }
float noise(vec2 co){
    vec3 q = fract(vec3(co.xyx)*vec3(0.1031,0.11369,0.13787));
    q += dot(q,q.yzx+19.19);
    return fract((q.x+q.y)*q.z)-.5;
}
void main() {
    vec3 n=normalize(N);
    vec3 eye=normalize(vec3(-P.x,-P.y,focal-P.z));
    float side=face > 1.5 ? 1. : 0.;
    float bevel=face > .5 ? 1. : 0.;
    vec3 L=normalize(vec3(lamp.x,0.78,0.55));
    float light=max(.0,dot(L,n));
    float grazing=pow(1.-max(0.,dot(n,eye)),3.);
    float x=tex.x/lineWidth;
    float t=clamp(tex.y,0.,1.);
    float y=.40+.08*x-.04*lamp.x+.06*sin(x*3.9+lamp.y*3.);
    float grain=noise(tex*220.);
    float buff=.5+.5*sin(tex.y*1020.+noise(tex*157.)*1.2);
    float r=.5+.5*cos((x+.12*t-.1*lamp.y)*5.1);
    float a=smoothstep(-.08,1.11,t)*.74+t*.26;
    vec3 ink=mix(toe,top,a);
    ink=ink*(.89+.14*light+.055*r);
    ink*=1.+.018*grain+.004*(buff-.5);
    vec3 mirror=reflect(-eye,n);
    float ds=x-.12*(t-.5)-lamp.y;
    float spill=.082*spot(ds,.22)+.145*spot(ds,.049)+.105*spot(ds,.010);
    float band=.043*spot(t-y,.14)+.055*smoothstep(y,y+.012,t);
    float sun=.8*pow(max(0.,dot(mirror,L)),44.);
    float edge=.2+.8*max(0.,n.y-.7*n.x);
    float hot=spot(ds,.055)*(.24+.76*edge);
    float bright=.5*spot(t-.962,.036)*(.24+.7*r);
    vec3 metal=mix(.58*wall,shine,.02+.61*light);
    metal+=(.05+.41*spot(mirror.y-.42,.28))*shine;
    metal=mix(metal,metal*.62+.22*wall,side);
    metal+=shine*(sun+.24*grazing+.6*hot);
    float roll=clamp(.44*light+.79*sun-.32*n.y+.05*hot,.0,1.);
    vec3 rim=mix(ink,metal,clamp(.23+.96*(1.-dot(eye,n))+side,0.,1.));
    vec3 C=mix(ink,rim,bevel);
    C+=shine*lamp.z*(spill+band+bright*.28)*(1.-.65*side);
    C+=shine*lamp.w*(.6*spot(t-.985,.031)+.055)*(.45+.55*r);
    C=clamp(C,0.,1.);
    color=vec4(C*opacity,opacity);
}
"""


def unit(x):
    return min(1.,max(0.,x))


def smooth(j,a,b):
    t=unit((j-a)/(b-a))
    return t*t*(3.-2.*t)


def brake(j,a,b):
    t=unit((j-a)/(b-a))
    return 1.-(1.-t)**4*(1.+4.*t)


def rotation(yaw,pitch,bank):
    """Extrinsic line bank in image coordinates. Local yaw, then pitch."""
    a,b,c=map(radians,(yaw,pitch,-bank))
    rx=np.array(((1,0,0),(0,cos(b),-sin(b)),(0,sin(b),cos(b))))
    ry=np.array(((cos(a),0,sin(a)),(0,1,0),(-sin(a),0,cos(a))))
    rz=np.array(((cos(c),-sin(c),0),(sin(c),cos(c),0),(0,0,1)))
    return rz @ ry @ rx


@dataclass(frozen=True)
class Pose:
    text: str
    x: float
    y: float                  # baseline at the centre of the line
    cap: float
    face: str='cloud'
    tiny: bool=False          # italic alphabet
    alpha: float=1.
    gap: float=-.044
    bank: float=0.
    yaw: float=0.
    pitch: float=0.
    bow: float=0.             # cap units of vertical lift at the edges
    wrap: float=0.            # cap units of depth at the edges
    skew: float=1.
    depth: float=1.
    light: float=-.75
    phase: float=0.           # key position in line widths
    polish: float=.6
    flash: float=0.
    focus: float=.37
    rise: float=1.            # 0..1.6, stagger from left to right
    turn: float=24.
    lag: float=.55
    focal: float=2150.
    trail: float=0.           # horizontal and vertical lens blur, in pixels
    drop: float=0.
    aim: float=.0             # front-on fraction of line foreshortening
    lamp: float=0.
    wave: float=0.            # local flutter in degrees


def _color(code):
    return tuple(int(code[k:k+2],16)/255. for k in (0,2,4))


@lru_cache(2)
def font(tiny):
    root=Path(os.environ.get('ONE_PETAL_GLYPHS',
                            Path(__file__).resolve().parents[1]/'glyphs'/'assets'))
    return Letters(root/('italic.npz' if tiny else 'main.npz'))


def block(p):
    """Generate each movable letter plane. Bounds and geometry share the lens."""
    f=font(p.tiny)
    positions,width=f.pens(p.text,p.gap)
    block_frame=rotation(p.yaw,p.pitch,p.bank)
    for n,(char,x) in enumerate(zip(p.text,positions)):
        if char==' ':
            continue
        k=f.index[char]
        left,bottom,right,top=f.data['bounds'][k]
        cx=float(left+right)*.5
        dx=cx+x-width*.5
        r=dx/(width*.5)
        progress=brake(p.rise-p.lag*(r*.5+.5),0.,1.)
        miss=1.-progress
        opacity=unit(p.alpha)*smooth(progress,.006,.63)
        if opacity<.001:
            continue
        tilt=-np.degrees(atan2(p.bow*4.*r,width*p.skew))
        yaw=-np.degrees(atan2(p.wrap*4.*r,width*p.skew))
        lift=p.wave*sin(p.phase*4.+n*.8)
        local=(dx*p.skew,p.bow*r*r+.5-miss*.44+lift*.004,p.wrap*r*r-.84*miss)
        basis=block_frame @ rotation(yaw+lift+miss*p.turn*.38,miss*p.turn,tilt+lift*.6-miss*4.)
        dims=(p.cap*p.skew,p.cap,p.cap*p.depth)
        pivot=block_frame @ (np.array(local)*p.cap)
        screen=np.array([p.x-W/2,H/2-p.y,0.])
        xyz=screen+pivot
        # Foreshortening stays centred on the lens point when aim is zero.
        xyz[:2]-=screen[:2]*(p.aim*pivot[2]/p.focal)
        yield (p.tiny,char,cx,dx,width,opacity,basis,dims,xyz,
               (left-cx,right-cx,bottom-.5,top-.5))


_CORNERS=np.array([[x,y,z] for x in (0,1) for y in (0,1) for z in (0,1)])


def bounds(glyphs,focal):
    """Project the eight corners of each extruded glyph. Return continuous box."""
    boxes=[]
    for _,_,_,_,_,_,basis,dims,position,(a,b,c,d) in glyphs:
        corners=(_CORNERS*np.array([b-a,d-c,.047])+[a,c,-.047])*dims
        world=corners @ basis.T+position
        s=1.-world[:,2:]/focal
        if (s<.18).any():
            return 0.,0.,float(W),float(H)
        xy=world[:,:2]/s*[1.,-1.]+[W/2,H/2]
        boxes.append(xy)
    if not boxes:
        return 0.,0.,0.,0.
    xy=np.vstack(boxes)
    x,y=xy.min(0)
    x1,y1=xy.max(0)
    return x,y,x1,y1


def soften(tile,s,dx,dy):
    blur=max(float(s),.2)
    if blur>=3.:
        scale=max(2,int(blur/1.7))
        a,b=tile.shape[:2]
        m=cv2.resize(tile,(max(2,b//scale),max(2,a//scale)),interpolation=cv2.INTER_AREA)
        # Compensate area filtering. The tile is padded before filtering.
        m=cv2.GaussianBlur(m,(0,0),max(.56,blur/scale-.09))
        tile=cv2.resize(m,(b,a),interpolation=cv2.INTER_LINEAR)
    elif blur>.24:
        tile=cv2.GaussianBlur(tile,(0,0),blur)
    length=float(np.hypot(dx,dy))
    if length>1.25:
        # A subpixel line kernel avoids full-frame shutter replicas.
        k=int(np.ceil(min(64.,length)*.5))+2
        line=np.zeros((k*2+1,k*2+1),np.uint8)
        vec=np.rint(np.array([dx,dy])*128.*min(1.,64./length)).astype(int)
        cv2.line(line,tuple(k*256-vec),tuple(k*256+vec),255,1,cv2.LINE_AA,8)
        if line.any():
            tile=cv2.filter2D(tile,-1,line.astype('f4')/line.sum())
    return tile


class Stage:
    """Four-sample depth buffer for the actual mesh. No alpha sorting of faces."""
    def __init__(self):
        ctx=gl.create_standalone_context(backend='egl',require=330)
        self.ctx=ctx
        self.shader=ctx.program(vertex_shader=VERTEX,fragment_shader=FRAGMENT)
        self.draw=ctx.framebuffer(ctx.renderbuffer((W,H),4,samples=4),
                                  ctx.depth_renderbuffer((W,H),samples=4))
        self.flat=ctx.framebuffer(ctx.renderbuffer((W,H),4))
        self.cache={}

    def vao(self,tiny,ch):
        key=tiny,ch
        if key not in self.cache:
            v,f,n,zone=font(tiny).shape(ch)
            data=np.column_stack((v[f].reshape(-1,3),n.reshape(-1,3),np.repeat(zone,3)))
            buf=self.ctx.buffer(data.astype('f4').tobytes())
            self.cache[key]=self.ctx.vertex_array(self.shader,[(buf,'3f 3f 1f','a_position',
                                                                   'a_normal','a_face')])
        return self.cache[key]

    def render(self,p):
        planes=list(block(p))
        box=bounds(planes,p.focal)
        full=np.zeros((H,W,4),np.float32)
        if not planes:
            return full,box
        pad=int(7+4*p.focus+.55*np.hypot(p.trail,p.drop))
        x0,y0,x1,y1=[int(v) for v in box]
        x0=max(0,x0-pad)
        y0=max(0,y0-pad)
        x1=min(W,x1+pad)
        y1=min(H,y1+pad)
        if x1<=x0 or y1<=y0:
            return full,box
        viewport=(x0,H-y1,x1-x0,y1-y0)
        ctx,pr=self.ctx,self.shader
        self.draw.use()
        ctx.enable_only(gl.DEPTH_TEST)
        ctx.scissor=viewport
        self.draw.clear(0.,0.,0.,0.,depth=1.,viewport=viewport)
        for name,value in zip(('top','toe','wall','shine'),PAINT[p.face]):
            pr[name].value=_color(value)
        pr['focal'].value=p.focal
        pr['lamp'].value=(p.light,p.phase,p.polish,p.flash)
        for tiny,ch,cx,dx,width,alpha,basis,dims,xyz,_ in planes:
            pr['lineWidth'].value=width
            pr['uv'].value=(cx,dx)
            pr['opacity'].value=alpha
            pr['basis'].write(basis.T.astype('f4').tobytes())
            pr['position'].value=tuple(xyz)
            pr['dims'].value=dims
            self.vao(tiny,ch).render(gl.TRIANGLES)
        ctx.scissor=None
        ctx.copy_framebuffer(self.flat,self.draw)
        buf=self.flat.read(viewport=viewport,components=4,alignment=1)
        tile=np.frombuffer(buf,np.uint8).reshape(y1-y0,x1-x0,4)
        out=cv2.cvtColor(tile[::-1],cv2.COLOR_RGBA2BGRA).astype('f4')
        out[:,:,3]*=1./255.
        full[y0:y1,x0:x1]=soften(out,p.focus,p.trail,p.drop)
        return full,box


@lru_cache(1)
def stage():
    return Stage()


def shoot(p):
    return stage().render(p)
