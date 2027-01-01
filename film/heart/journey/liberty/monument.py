"""Local-metre additions to Liberty. Preserve the earlier hand-refined bronze.

Input is the verified West mesh. The bronze is subject to CC BY 4.0.
See HANDOFF.md and ../../liberty/README.md for credits and adaptation notes.
"""
import numpy as np
from heart.liberty.build import (Sculpture, normal, ramp, COPPER, GOLD, GRANITE,
                                 LIMESTONE, IRON, WINDOW, DARK)
from heart.liberty.stone import Faces

TAU = 2*np.pi
KEYS = 'v f n m ao tint lamp'.split()
POINT = {'v', 'n', 'ao', 'tint', 'lamp'}


def subset(data, keep):
    f = data['f'][keep]
    used, ix = np.unique(f, return_inverse=True)
    return {k: data[k][used] for k in POINT} | {
        'f': ix.reshape(-1, 3).astype('i4'), 'm': data['m'][keep]}


def join(parts):
    index = np.cumsum([0]+[len(q['v']) for q in parts[:-1]]).astype('i4')
    return {k: np.concatenate([p[k]+j if k=='f' else p[k]
                               for p,j in zip(parts,index)]) for k in KEYS}


def paint(obj, sky=219., light=90., tone=200., seed=2219):
    v,f,m,n = obj.closed()
    rng = np.random.default_rng(seed)
    noise = np.clip(rng.standard_normal(len(v)), -2, 2)
    ao = np.clip(sky+12*n[:,2]+5*noise, 38, 255).astype('u1')
    if callable(light):
        lamp = light(v,n)
    else:
        lamp = light*(.75+.25*np.abs(n[:,1])-.18*n[:,2])
    tint = np.clip(tone+noise[:,None]*4+np.zeros((1,3)), 151, 250).astype('u1')
    return dict(v=v,f=f,n=n,m=m,ao=ao,tint=tint,lamp=np.clip(lamp,0,255).astype('u1'))


def contour(data):
    """Recut the cheek planes, restore robe ridges and soften the tiny casting grain."""
    v,f = data['v'],data['f']
    x,y,z = v.T
    tx = x-1.29
    ax = abs(tx)
    face = ramp(-y,1.65,2.3)*ramp(z,29.66,30.1)*ramp(z,33.6,33.1)
    eye = np.exp(-((ax-.595)/.33)**4)
    nose = np.exp(-(tx/.22)**2)
    face *= ramp(ax,1.72,1.29)
    def band(c,r):
        return np.exp(-((z-c)/r)**2)
    # Real eye openings are tucked under broad, squared brow planes.
    cheek = np.exp(-((ax-.86)/.44)**2)*band(31.44,.56)
    chin = np.exp(-(ax/.79)**4)*band(30.27,.31)
    delta = (.068*cheek+.111*chin+.058*nose*band(31.74,.68)
             +.055*eye*band(32.24,.19)-.026*eye*band(31.99,.055))
    x += tx*(.051*face*band(30.35,.46))
    z -= face*(.042*eye*band(31.90,.081)+.087*chin)
    y -= face*delta
    # Hair beneath the diadem. The low ridges converge at the central part.
    hair = ramp(z,32.53+.44*np.exp(-(tx/.76)**2),32.84+.46*np.exp(-(tx/.76)**2))
    hair *= ramp(z,34.17,33.72)*ramp(ax,2.26,1.57)*ramp(-y,1.85,2.47)
    y -= hair*(.052+.024*np.sin(34.*tx+np.tanh(tx*3.5)*np.cos((z-33.31)*5.)))
    # Strengthen the diagonal mantle without repeating a wave across its silhouette.
    robe = ramp(z,3.,8.)*ramp(z,29.,26.4)*ramp(-y,1.74,3.74)
    robe *= ramp(x,-4.34,-2.97)*ramp(x,5.44,4.27)
    shift = np.zeros(len(v), 'f4')
    for x0,a,b,lo,hi,s,w in [
        (2.16,.91,-.005,21.,27.,.102,.201), (2.58,.73,-.012,18.,27.5,.125,.16),
        (1.15,.56,-.013,15.,26.1,.099,.216),(.96,.35,-.026,10.,23.,.092,.22),
        (1.12,.201,.018,8.,19.,.069,.23), (3.71,.15,-.002,13.,25.,.109,.24),
        (2.74,.03,.005,9.,21.,.08,.184), (-1.42,.41,.002,7.,14.,.11,.22)
    ]:
        t = z-hi
        dx = x-x0-a*t-b*t*t
        shape = np.exp(-(dx/w)**2)-.58*np.exp(-((dx-w*1.45)/(w*1.73))**2)
        shift += s*shape*ramp(z,lo,lo+1.9)*ramp(z,hi,hi-1.25)
    y -= shift*robe
    # The tablet and the raised hand are more legible when the amber fill
    # catches their front facets. Brighten the folds at the hem independently.
    area=ramp(x,4.05,6.0)*ramp(z,15.7,19.2)*ramp(z,26.5,25.3)
    area*=ramp(-y,-.83,1.1)
    base=ramp(z,-.093,.53)*ramp(z,5.4,2.35)*ramp(-y,1.63,3.78)
    hand=ramp(z,36.,38.8)*ramp(z,42.7,42.04)*ramp(-y,3.3,4.86)
    data['lamp']=np.uint8(np.clip(data['lamp'].astype('f4')+
                                   (58*area+43*base+42*hand)*(.3+.7*data['ao']/255.),0,255))
    # Recalculate normals in the modified region. Retain the prior crease splits.
    a,b,c = v[f].transpose(1,0,2)
    area = np.cross(b-a,c-a)
    n = normal(np.stack([np.bincount(f.ravel(),weights=np.repeat(k,3),minlength=len(v))
                         for k in area.T], axis=1)).astype('f4')
    data['n'] = n
    # A folded triangle at a ray tip needs its own normal after any sculpting change.
    bad = np.sum(area*n[f].mean(1),axis=1)<=1e-13
    if np.any(bad):
        points=f[bad].ravel()
        for k in POINT:
            extra = np.repeat(normal(area[bad]),3,axis=0) if k=='n' else data[k][points]
            data[k] = np.concatenate([data[k],extra])
        data['f'][bad] = np.arange(len(v),len(v)+len(points)).reshape(-1,3)
        data = subset(data,np.ones(len(f),dtype=bool))
    return data


def diadem():
    """Twenty-five recessed, individual arched openings between raised uprights."""
    obj = Sculpture()
    def arc(t,h,d):
        c=np.cos(t)
        return np.stack((1.27+(2.21+d)*np.sin(t),-.93-(1.915+d)*c,
                         33.18+1.02*c+h-.085*np.sin(t)),axis=-1)
    theta=np.linspace(-1.32,1.32,151)
    obj.patch([arc(theta,h,d) for h,d in [
        (-.50,-.42),(-.427,.061),(-.38,.138),(-.308,.112),(-.275,.026),
        (.29,.026),(.32,.117),(.40,.141),(.447,.082),(.46,-.36)]],COPPER)
    for i in range(25):
        t=(i-12)*.104
        tx=np.linspace(t-.039,t+.039,9)
        hood=.181+.099*np.sqrt(np.maximum(0.,1.-((tx-t)/.039)**2))
        # Raised bronze frame, with real setbacks around the glass and transom.
        obj.patch([arc(tx,-.294,.057),arc(tx,hood,.057)],WINDOW)
        obj.patch([arc(tx,hood,.06),arc(tx,hood+.014,.13),arc(tx,.316,.122)],DARK)
        for j in (-1,1):
            tt=t+j*.041
            obj.bar([arc(tt,-.324,.126),arc(tt,.207,.136),
                     arc(tt-j*.006,.247,.135)],.0185,COPPER,7)
        if i!=24:
            obj.bar([arc(t+.052,-.331,.103),arc(t+.052,.344,.128)],.029,DARK,8)
    return paint(obj,light=lambda v,n: 97.+87.*np.abs(n[:,1]))


def torch():
    obj=Sculpture()
    # The narrow lattice is seen in silhouette against the reflected gold.
    def radial(t,r,z):
        return np.stack([-3.46+r*np.cos(t),-6.31+r*np.sin(t),
                         np.broadcast_to(z,np.shape(t))],axis=-1)
    for i in range(18):
        t=i*TAU/18
        a=np.linspace(0,1,9)
        for side in (-1,1):
            obj.bar(radial(t+side*(a-.35)*.285,1.55-.152*a,42.77+.822*a),
                    .027,COPPER,7)
        obj.bar([radial(t,.512,42.15),radial(t,.936,42.26),
                 radial(t,1.36,42.49)], [.057,.05,.028],DARK,6)
    # Torch shaft fluting and upper collar.
    obj.lathe([-3.46,-6.31],[(41.94,.64),(42.02,.698),(42.08,.705),
                              (42.12,.64),(42.3,.67)],COPPER,76)
    return paint(obj,light=144.)


def stonework():
    """Model projected granite, fluted piers, the inset panel and low parapets."""
    obj=Sculpture()
    a=Faces()
    rng=np.random.default_rng(430883)
    for x in (-2.93,0.,2.93):
        a.prism(x,1.95,-11.85,-10.87,7.25,7.88)
        a.prism(x,1.84,-11.64,-11.02,7.86,7.914,LIMESTONE)
        a.prism(x,2.03,-10.97,-10.80,7.59,7.95)
        a.prism(x,1.03,-10.79,-10.38,7.032,7.115,IRON)
        a.prism(x,.93,-10.79,-10.435,7.10,7.146,DARK)
        a.prism(x,1.08,-10.52,-10.37,7.13,7.20)
    for x in (-4.395,-1.465,1.465,4.395):
        a.prism(x,1.14,-11.9,-10.88,7.72,7.991)
        for i in range(-2,3):
            a.prism(x+.202*i,.112,-10.91,-7.57,7.917,8.0,lip=.008)
        a.prism(x,1.35,-7.64,-7.49,7.76,8.101,LIMESTONE)
    a.prism(0,10.13,-16.55,-12.67,7.57,8.494)
    for x in (-4.52,4.52):
        a.prism(x,1.05,-16.5,-12.55,8.46,8.64)
        a.prism(x-.51*np.sign(x),.128,-15.91,-13.30,8.471,8.606,LIMESTONE)
    a.prism(0,10.14,-16.58,-15.89,8.47,8.675)
    a.prism(0,10.14,-13.44,-12.58,8.47,8.675)
    a.prism(0,10.34,-16.79,-16.56,8.05,8.659)
    a.prism(0,10.4,-17.91,-16.75,8.15,8.56)
    for j in range(3):
        a.course((-3.96,3.96),8.50,-15.88+.814*j,-15.06+.814*j,3+j%2,rng,
                 rough=.014)
    for x in np.linspace(-8.12,8.12,10):
        a.prism(x,.84,-22.31,-21.86,8.47,9.401)
        p=(x-.42,-9.401,-21.86)
        q=(x+.42,-9.401,-21.86)
        h=(x,-9.401,-21.54)
        a.quad(p,q,h,h)
        a.quad(p,h,(x,-8.75,-21.54),(p[0],-8.75,p[2]))
        a.quad(h,q,(q[0],-8.75,q[2]),(x,-8.75,-21.54))
    # Square gallery openings above the observation terrace.
    a.prism(0,1.49,-2.866,-2.765,6.33,6.566)
    a.prism(0,1.76,-2.776,-2.654,6.32,6.650)
    a.quad((-.86,-6.56,-2.654),(.86,-6.56,-2.654),(0,-6.56,-2.131),
           (0,-6.56,-2.131))
    for x in (-.64,.64):
        a.prism(x,.16,-4.68,-2.77,6.32,6.618)
    a.prism(0,12.78,-2.819,-2.657,6.21,6.491,LIMESTONE)
    for x in np.linspace(-8.09,8.09,6):
        a.prism(x,.53,-4.699,-3.43,8.37,8.553)
        a.prism(x,.42,-3.444,-3.357,8.37,8.523)
    for z in (-4.579,-3.921):
        a.prism(0,16.88,z-.074,z+.074,8.30,8.474)
    a.emit(obj)
    def lit(v,n):
        x,y,z=v.T
        t=np.minimum(abs(x),abs(y))
        return 53.+78*ramp(-n[:,2],-.51,.65)+36*np.cos(t*.743)-21*ramp(z,-6.,-2.)
    return paint(obj,sky=209,light=lit)


def rustication():
    """Project rough split-face blocks at the four corners. Keep the joints open."""
    obj=Sculpture()
    rng=np.random.default_rng(87017)
    # Offset each rugged block face with a darker undercut and a shallower bevel.
    levels=[(-17.634+i*.753,-16.918+i*.753,8.34-i*.086,5.1,8.34-i*.086)
            for i in range(6)]
    levels += [(-12.451+i*.711,-11.766+i*.711,7.71,4.99,7.71) for i in range(8)]
    u=np.linspace(0,1,8)[None,:]
    v=np.linspace(0,1,6)[:,None]
    mid=np.clip(5.3*np.minimum.reduce(np.broadcast_arrays(u,1-u,v,1-v)),0,1)
    for iz,(z0,z1,depth,x0,x1) in enumerate(levels):
        edges=(x0,x0+.82,x1-.605,x1) if iz%2 else (x0,x0+(x1-x0)*.56,x1)
        for xa,xb in zip(edges,edges[1:]):
            for sign in (-1,1):
                x=(xa+.009+(xb-xa-.018)*u)*sign+v*0
                z=z0+(z1-z0)*v+u*0
                d=depth+.065+mid*(.118+rng.random()*.094+rng.normal(0.,.044,x.shape))
                x=x+rng.normal(0.,.029,x.shape)*mid
                z=z+rng.normal(0.,.023,x.shape)*mid
                p=np.stack([x,-d,z],axis=-1)
                if sign<0:
                    p=p[:,::-1]
                for _ in range(4):
                    obj.patch(p,GRANITE,flat=True)
                    p=p[:,:,[1,0,2]]*[-1.,1.,1.]
    def light(v,n):
        x,y,z=v.T
        return 59.+68.*ramp(-n[:,2],-.62,.61)+31.*ramp(z,-14.,-7.5)
    return paint(obj,sky=191,light=light,tone=np.array([197.,193.,191.]))


def build(source):
    with np.load(source,allow_pickle=False) as a:
        data=dict(a)
    f,m=data['f'],data['m']
    v=data['v']
    # Earlier builder emits the contiguous figure, inscription, crown and torch.
    # Discover the boundaries from material runs and check the expected landmarks.
    starts=np.r_[0,np.flatnonzero(m[1:]!=m[:-1])+1]
    ends=np.r_[starts[1:],len(m)]
    bronze=np.argmax((ends-starts)*(m[starts]==COPPER))
    foot=int(starts[bronze])
    crown=int(ends[bronze]-7*100*2)
    gallery=int(starts[(starts>crown)&(ends-starts>1800)&(m[starts]==COPPER)][0])
    if not (-.5<v[f[foot:crown],2].min()<0 and 33<v[f[crown:gallery],2].min()<34
            and v[f[crown:gallery],2].max()<35 and v[f[gallery],2].min()>42):
        raise ValueError('Source mesh changed. Locate crown band and bronze before adapting.')
    ix=np.arange(len(m))
    parts={}
    fort=(ix<foot)&(v[f,2].max(1)<-27.4)
    parts['Fort Wood and stair landings']=subset(data,fort)
    upper=(ix<foot)&~fort
    # Mask the previous parapet posts. The front view has five recessed panels.
    p=v[f[upper]]; xy=np.abs(p[:,:,:2]); z=p[:,:,2]
    old=(z.min(1)>=-4.816)&(z.max(1)>-3.7)&(z.max(1)<-3.4)&(xy.max((1,2))>8.4)
    upper[np.flatnonzero(upper)[old]]=False
    parts['Granite pedestal and cornice']=subset(data,upper)
    parts['Copper figure and raised date']=contour(subset(data,(ix>=foot)&(ix<crown)))
    parts['Torch and ornate railing']=subset(data,(ix>=gallery)&(m!=GOLD))
    parts['Hammered gold flame']=gilded_flame()
    parts['Arched crown glazing and bronze mullions']=diadem()
    parts['Torch lattice and turned collar']=torch()
    parts['Gallery piers, sills and stepped frieze']=stonework()
    parts['Split granite corner faces']=rustication()
    return parts


def gilded_flame():
    """Raised repoussé ridges. The front elevation leans slightly to viewer right."""
    obj=Sculpture()
    center=np.array([-3.46,-6.31])
    # Each section is height, horizontal offset, depth offset and radius.
    for index,profile in enumerate([
        [(43.69,.0,0,.38),(43.80,.00,0,.55),(43.94,.014,.0,.703),
         (44.16,.041,.036,.839),(44.40,.068,.04,.872),(44.61,.116,.024,.842),
         (44.87,.198,.008,.693),(45.06,.239,.015,.536),(45.28,.37,.052,.38),
         (45.51,.451,.134,.227),(45.67,.518,.183,.106),(45.78,.56,.22,.004)],
        [(43.98,.188,.06,.506),(44.27,.326,.025,.617),(44.59,.475,-.081,.474),
         (44.92,.579,-.126,.332),(45.21,.748,-.113,.211),(45.49,.849,-.063,.165),
         (45.73,.838,-.008,.089),(45.88,.897,.038,.059),(46.,.923,.05,.001)],
        [(44.04,-.23,.07,.394),(44.26,-.36,.17,.471),(44.39,-.438,.178,.394),
         (44.58,-.529,.13,.299),(44.81,-.487,.038,.205),(45.0,-.54,.042,.098),
         (45.14,-.697,.04,.008)],
        [(44.21,.107,-.37,.492),(44.43,.03,-.47,.446),(44.64,.094,-.52,.396),
         (44.92,.171,-.54,.292),(45.22,.185,-.467,.168),(45.39,.234,-.38,.087),
         (45.58,.40,-.30,.003)]]):
        t=np.arange(68)[None,:]*TAU/68.
        z,x,y,r=np.asarray(profile).T[:,:,None]
        phase=8.*t-2.7*(z-43.8)+1.1*index
        radius=r*(1.+.073*np.sin(phase)+.032*np.sin(phase*2+1.61))
        obj.patch(np.stack([center[0]+x+radius*np.cos(t),center[1]+y+radius*np.sin(t),
                            z+.043*r*np.sin(t*3.+2.*z)*(z<45.90)],axis=-1),GOLD,True)
    def light(v,n):
        xy=normal(v[:,:2]-center)
        lobes=.5+.5*np.sin(9.*np.arctan2(xy[:,0],xy[:,1]))
        return 12.+245*ramp(-n[:,2],-.39,.72)*(.6+.4*lobes)
    return paint(obj,sky=238,light=light)
