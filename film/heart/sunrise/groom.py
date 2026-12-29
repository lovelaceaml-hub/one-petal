"""Swept roots and separate small locks in the bind space of the head."""
import numpy as np
from numpy import sin, cos, pi
from recut.walking import HEAD, rings_connect
from heart.people.tailoring import curve, band


def grow(coat,style,width):
    wave = np.random.default_rng(422+coat.id)
    ph = coat.id*2.124
    short = style<=1
    fitted = coat.fit
    high = 1.754+(.006 if fitted else .001)+.006*sin(ph)
    extent = {0:.068,1:.071,2:.178,3:.090,4:.191,5:.281}[style]
    cut = coat.id
    # A parting and a hairline fitted separately on each subject. Allow
    # one side to sweep back above the ear and the other to fall forward.
    hand = -1. if cut in (1,3,6,7,10) else 1.
    crest = [.006,.009,-.005,.013,.003,.005,.016,-.004,.008,.001,.007,.014,.004][cut]
    high += crest
    sweep = [.027,.015,.042,.016,.019,.034,.036,.050,.028,.026,.038,.048,.021][cut]
    root = coat.idx
    n = 96
    u = np.linspace(0.,1.,26)[:,None]
    def flow(a,u):
        front = curve((sin(a)+.15)*1.37)
        temple = band(sin(a),.116,.222)
        part = .5+.5*sin(ph+2.2*a)
        rim = 1.621-extent
        if short:
            low = rim+.099*front+.041*temple+.012*(style==1)
            low += (.009*sin(a+ph)+.005*cos(3.*a+.7*ph))*front
        else:
            low = rim+(1.671-rim)*curve((sin(a)-.24)*2.35)
            if style in (2,3):
                low = 1.553+.105*front+.033*temple
        parting = band(cos(a),.39*hand,.28)
        brow = curve((sin(a)-.42)/.334)
        low += brow*(sweep+.018*parting+.012*hand*cos(a))
        if short:
            low += .036*temple+(.019 if style==1 else .004)*(1.-front)
        elif style in (4,5):
            low += .035*hand*cos(a)*(1.-front)+.013*cos(3.*a+ph)*(1.-front)
        low += .004*sin(6.*a+ph)+.0031*cos(11.*a+ph)+.0025*cos(27.*a-ph)
        # Curl over the part at the temple. Long locks have different
        # release heights at the nape. They slide over the jacket collar.
        z = low+(high-low)*sin(u*pi*.5)
        t = curve((z-1.53)/.149)
        behind = curve((.05-sin(a))*2.25)
        az = a+(.125+.17*cos(ph))*t*(1.-front*.64)+.048*sin(6.*u+ph)
        az += .050*sin(2.*a+2.8*u)*behind
        az += hand*.285*brow*sin(pi*u)+.045*sin(3.*a+ph+u*5.)
        q = (z-1.64)/(high-1.64)
        radial = np.sqrt(np.maximum(.00011,1.-np.maximum(q,0.)**2))
        if short or style in (2,3):
            radial *= 1.-(.298 if short else .228)*curve((-q-.08)/.90)
        if short:
            radial *= 1.-(.112 if style==1 else .071)*curve((1.725-z)/.113)*(1.-brow)
        else:
            radial *= 1.+.115*curve((1.662-z)/.094)
        fine = cos(34.*a+sin(6.*u+ph)+2.2*sin(a*5))
        coarse = cos(9.*a+4.1*u+ph)+.53*sin(18.*a-u*4.-ph)
        radial *= 1.+.014*fine+.033*coarse+.010*cos(17.*a+2.8*u)
        cap = curve((z-1.602)/.117)
        broad = ((.091 if fitted else .084)*width+.002*sin(ph))
        x = broad*radial*cos(az)+cap*.009*sin(ph)-hand*.009*t*brow
        y = .012+(.110 if fitted else .117)*radial*sin(az)+.015*cap
        fall = curve((1.63-z)/.16)
        if style in (4,5):
            x += .013*fall*sin(17.*z+ph)+.011*fall*cos(11.*z+2.*a)
            y += fall*(-.053+.011*cos(26.*z+ph)+.004*coarse)
            x *= 1.+.084*fall
        if style in (2,3):
            x *= 1.-.193*fall
            y -= .025*fall
        if short:
            y -= .006*behind
            y -= .010*behind*curve((1.674-z)/.116)
        else:
            y -= .010*curve((1.675-z)/.061)*(1.-behind)*(.5+.5*hand*cos(a))
        x += .004*cap*hand*sin(3.*u)
        z += .009*cap*brow*cos(a)*hand-.004*parting*cap*brow
        z += .0058*part*cap*(1.-u)+.0026*coarse*(1.-u)
        return np.stack([x,y,z],-1),(.875+.078*fine+.092*coarse+.118*cap)
    a = np.arange(n)[None,:]*(2.*pi/n)
    layer,tint = flow(a,u)
    # Turn the free edge back underneath. A single flat cap across a
    # long bob would cover the neck and project in front of the face.
    inner = layer[:3][::-1].copy()
    inner[...,:2] *= .77
    inner[...,2] += .007
    layer = np.concatenate([inner,layer],axis=0)
    tint = np.concatenate([.68*tint[:3][::-1],tint],axis=0)
    f = rings_connect(n,len(layer))
    coat.add(layer,np.concatenate([f[:2*n*(len(layer)-1)],f[-(n-2):]]),
             coat.hair,HEAD,tint)
    # Many fine tangent ribbons follow one continuous flow. Taper both
    # tips and stochastically release the lower one off the main mass.
    for angle in np.linspace(-pi,pi,122,endpoint=False):
        b = np.linspace(0.,1.,13)
        rand = wave.uniform(-1.,1.,4)
        uu = b*(.71+.16*rand[0])+.016*rand[1]
        aa = angle+.028*rand[3]+.065*rand[1]*b+.012*sin(b*6.3+ph)
        loc,_ = flow(aa,uu)
        radius = .00039+.00076*(1.+rand[2])
        outward = .0013+(.0018+.0028*rand[0])*(1.-b)**2
        loc[:,0] += outward*cos(aa)
        loc[:,1] += outward*sin(aa)
        loc[:,2] -= (.006+.013*rand[1])*(1.-b)**2
        h = np.maximum(.00014,radius*sin(.05+pi*.94*b)**.51)
        coat.ribbon(np.column_stack((loc,h)),coat.hair*(.83+.41*rand[2]),HEAD,4)
    if style==3:
        # Loosely pinned back. Irregular arcs wrapped around a low bun.
        coat.globe((-.004,-.091,1.551),(.054,.049,.042),coat.hair*.89,HEAD,21,13)
        for i in range(33):
            k = np.linspace(0.,1.,14)
            theta = 2.*pi*i/33.+k*3.66
            x = -.004+.055*sin(theta)*sin(k*pi)
            y = -.090-.052*cos(k*pi)+.005*cos(4.*theta)
            z = 1.551+.041*cos(theta)*sin(k*pi)+.003*sin(5.*theta)
            coat.ribbon(np.column_stack([x,y,z,.005-.003*k]),coat.hair*(.9+.28*cos(i)),HEAD,5)
    if style==2:
        for j in range(38):
            t = np.linspace(0.,1.,14)
            phi = j*2.013+.39*sin(4.*t+j)
            length = .172+.049*sin(3.4*j)
            radius = .019+.016*sin(t*pi)+.006*sin(j)
            x = -.012+.016*sin(t*5.+ph)+radius*cos(phi)
            y = -.076-.072*curve(t*2.4)+radius*sin(phi)
            z = 1.595-length*t
            coat.ribbon(np.column_stack([x,y,z,.013*(1.-t**3*.968)]),
                        coat.hair*(1.+.33*sin(j)),HEAD,6)
    if not short:
        coat.locks = slice(root,coat.idx)
