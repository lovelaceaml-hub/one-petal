"""Original luminous artwork for screens and the theatre face."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageFont,ImageDraw
from heart.boulevard import marquee

def theatre():
    # A pearlescent enamel face with a recessed inlay and raised gold letters.
    w,h=2400,848
    x=(np.arange(w)+.5)/w
    y=(np.arange(h)+.5)[:,None]/h
    yy=(y+.129*(2*x-1)**2)
    c=np.ones((h,w,3),'f4')*[3.,20.,30.]
    c+=(np.exp(-((yy-.495)/.37)**2)*np.exp(-((x-.5)/.49)**2))[...,None]*[0,36,46]
    c+=(np.exp(-((yy-.14)/.14)**2))[...,None]*[32,14,4]
    tmp=Image.new('L',(w,h))
    d=ImageDraw.Draw(tmp)
    fonts=Path(__file__).resolve().parents[2]/'assets/fonts'
    f=ImageFont.truetype(str(fonts/'SourceSans3-Black.ttf'),456)
    line='LAS VEGAS'
    def line_at(y1):
        # A condensed hand-set line with contrasting vertical and corner bevels.
        sizes=[f.getlength(k) for k in line]
        gap=(w*.852-sum(sizes))/(len(line)-1)
        x1=w*.074
        for ch,ww in zip(line,sizes):
            d.text((round(x1),y1),ch,fill=255,font=f,anchor='ls')
            x1+=ww+gap
    line_at(526)
    a=np.asarray(tmp)
    offset=np.maximum.reduce([np.roll(a,(i,-i//2),(0,1)) for i in range(0,27,3)])
    def paint(m,colour):
        c[:]+=m[...,None]*(colour-c)
    paint(cv2.GaussianBlur(offset,(0,0),18)/255.,np.array([0.,7.,13.]))
    paint(offset/255.,np.array([142.,60.,16.]))
    edge=cv2.distanceTransform(a,cv2.DIST_L2,5)
    z=np.gradient(edge,axis=0)
    lit=np.where(edge<6,.754+.24*z,1.0)
    gold=.79+.23*np.exp(-((yy-.35)/.22)**2)
    paint(a/255.,np.clip(np.array([297.,221.,135.])*(gold*lit)[...,None],0,255))
    inside=np.where((edge>8)&(edge<11),.76,0)
    paint(inside,np.array([151.,80.,24.]))
    # Shallow gold chevrons. The face is gently scalloped in geometry.
    for y0,sz in [(.126,.006),(.157,.002),(.754,.003),(.814,.003),(.873,.008)]:
        dist0=np.abs(y-y0)
        b=((dist0<sz)*(x>.051)*(x<.949)).astype(float)
        paint(b,np.array((255.,169.,78.)))
    for pos in (w*.5,w*.5-140,w*.5+140):
        cx=round(pos);cy=round(.797*h)
        cv2.ellipse(c,(cx,cy),(27,9),0,0,360,(252.,187.,102.),-1,cv2.LINE_AA)
    return np.clip(c,0,255).astype('u1')

def theatre_bill():
    # Near the first pedestrian bridge, a small amber and red cabaret bill.
    # Letters are drawn on an offset enamel face with an incandescent bezel.
    h,w=864,1536
    X,Y=np.meshgrid(np.arange(w,dtype='f4')/w,np.arange(h,dtype='f4')/h)
    rgb=np.zeros((h,w,3),'f4')
    rgb+=np.float32([8.,8.,24.])
    dy=Y-.52
    for d in (.21,.61,.93):
        plume=np.exp(-((X-d+.17*dy)/.115)**2)
        rgb+=plume[...,None]*[35,5,3]
    drift=np.cos(27.*X+3.7*dy)
    rgb+=np.float32([14.,4.,8.])*(1.+drift)[...,None]
    f=Path(__file__).resolve().parents[2]/'assets/fonts'
    text=Image.new('L',(w,h))
    draw=ImageDraw.Draw(text)
    title=ImageFont.truetype(str(f/'ArchivoBlack-Regular.ttf'),374)
    draw.text((w//2,447),'SHOW',fill=255,font=title,anchor='ms')
    under=ImageFont.truetype(str(f/'SourceSans3-Bold.ttf'),186)
    mark='TONIGHT'
    step=(1170-sum(under.getlength(k) for k in mark))/(len(mark)-1)
    x=(w-1170)/2
    for k in mark:
        draw.text((round(x),680),k,fill=255,font=under,anchor='ls')
        x+=under.getlength(k)+step
    a=np.asarray(text)
    lit=a/255.
    env=cv2.distanceTransform(a,cv2.DIST_L2,5)
    border=np.clip((env-2.)/6.,.0,1.)*np.clip((13.-env)/4.,.0,1.)
    mask=cv2.GaussianBlur(lit,(0,0),22)
    rgb+=mask[...,None]*[108.,26.,11.]
    rgb+=lit[...,None]*np.where((Y<.53)[...,None],[114.,23.,9.],[149.,148.,106.])
    rgb+=border[...,None]*[175.,165.,86.]
    cx,cy=122,135
    for z in (90,516,767):
        cv2.line(rgb,(109,z),(1424,z),(185,56,17),4,cv2.LINE_AA)
        if z!=516:
            for x in range(cx,1420,40):
                cv2.circle(rgb,(x,z),9,(255,187,72),-1,cv2.LINE_AA)
    return np.uint8(np.clip(rgb,0.,255.))

def pictures(out):
    cv2.setNumThreads(1)
    # Other panels carry original patterns, with no advertising or logos.
    def save(n,p):p=np.ascontiguousarray(p,dtype='u1'); np.array([p.shape[1],p.shape[0]],'i4').tofile(out/(n+'.size'));p.tofile(out/(n+'.rgb'))
    save('first',marquee.art())
    save('gold',theatre())
    save('show',theatre_bill())
    h,w=864,1536
    x=np.arange(w,dtype='f4')[None,:]/w
    y=np.arange(h,dtype='f4')[:,None]/h
    for i in range(8):
        rnd=np.random.default_rng(67231+i)
        c=np.zeros((h,w,3),'f4')
        colors=[
            ((.91,.07,.23),(.17,.25,.74),(1.,.49,.19)),
            ((.03,.73,.71),(.62,.12,.39),(1.,.8,.3)),
            ((1.,.29,.055),(.8,.042,.32),(1.,.62,.16)),
            ((.98,.4,.05),(.94,.062,.042),(.95,.38,.21)),
            ((.17,.34,.82),(.77,.2,.74),(.45,.74,1.)),
            ((.19,.76,.88),(.07,.18,.61),(.38,.70,.95)),
            ((.86,.06,.23),(.55,.075,.64),(.92,.38,.28)),
            ((.74,.26,.8),(.12,.68,.99),(.84,.28,.86)),
        ]
        a,b,e=colors[i]
        ang=i*2.37
        u=np.cos(ang)*x+np.sin(ang)*y
        v=-np.sin(ang)*x+np.cos(ang)*y
        q=np.sin(3.4*x-1.24*np.cos(4.*y)+i)
        c+=np.array(a)*(.50-.36*q)[...,None]+np.array(b)*(.50+.36*q)[...,None]
        if i%3==0:
            for j in range(6):
                r=np.hypot(1.5*x-.3*i+.7*np.sin(j*3.14),y-.56)
                c+=np.array(e)*np.exp(-((r-.42-.064*j)/(.012+.011*(j%2)))**2)[...,None]
            c*=.22+.78*np.clip(.26+.25*q+.65*np.cos(12.*u+np.sin(6.*v)),.0,1)[...,None]
        elif i%3==1:
            for j in range(8):
                xx=v+u*u*.3
                n=np.sin(11.*xx+j*1.17)
                m=np.exp(-(n*n)*(.3+4*j))*.23
                c+=np.array(e)*m[...,None]*np.cos(5*u-.4*j)[...,None]
            c*=.26+.73*(.6+.4*np.cos(8*v+np.cos(7*u)))[...,None]
        else:
            z=np.sin(14*u+np.cos(9*v))
            c*=.18+.82*(.5+.5*z)[...,None]
            c+=np.maximum(0,np.cos(5*x+2.6*np.sin(3*y)))[...,None]*np.array(e)*.91
        for j in range(220):
            r=int(rnd.uniform(1,10))
            cv2.circle(c,(int(rnd.uniform(0,w)),int(rnd.uniform(0,h))),r,
                       tuple(float(a)for a in np.array(e)*rnd.uniform(.5,1.5)),-1,cv2.LINE_AA)
        save('board'+str(i),np.uint8(np.clip(c,0,1)**.73*255))
