"""Inspect moments around the narration, smooth perspective, and scale changes on the encoded file."""
from pathlib import Path
import argparse,numpy as np,cv2,av
from scipy.optimize import minimize_scalar
from PIL import Image,ImageFont,ImageDraw
import spec
from flight_curve import FIRST,LAST,rate,logwidth
cv2.setNumThreads(1)
def assess(movie,offset=FIRST,last=LAST,pairs=()):
    f=av.open(str(movie));v=f.streams.video[0];ctx=v.cctx if hasattr(v,'cctx') else v.codec_context;ctx.thread_count=1
    assert ctx.width==1920 and ctx.height==1080
    def decode(i,colour=True):
        k=i-offset
        if k<0:raise ValueError('Frame precedes file')
        tick=int(round((k/24)/v.time_base))
        f.seek(tick,stream=v,backward=True,any_frame=False)
        for frame in f.decode(v):
            j=int(round(float(frame.time)*24))
            if j==k:break
            if j>k:raise ValueError((i,tick,j))
        else:raise RuntimeError('Could not seek to frame '+str(i))
        # Review display RGB. Analysis uses the original luma plane.
        y=np.frombuffer(frame.planes[0],'<u2').reshape(1080,-1)[:,:1920]
        y=np.maximum(0,(y.astype('f')-64)*255./876)
        im=frame.to_ndarray(format='bgr24') if colour else None
        return im,y
    sheet=[]
    ids=(2016,2049,2052,2069,2078,2085,2114,2129,2155,2173,2198,2229,2255,2275,2280,2292,
         2309,2332,2350,2365,2379,2389,2404,2417,2424,2439,2451,2460,2474,2484,2490,2495)
    fontdir=Path(spec.__file__).resolve().parent/'assets/fonts'
    mask=Image.new('L',(1920,1080),0)
    draw=ImageDraw.Draw(mask)
    font=ImageFont.truetype(str(fontdir/'InterDisplay-Light.otf'),104)
    draw.text((960,561.6),spec.TEXT[6][3],fill=255,font=font,anchor='ms')
    target=np.asarray(mask)>236
    out=cv2.dilate(np.uint8(target),np.ones((19,19),'u1'))
    surround=(out==1)&(np.asarray(mask)<4)
    for i in (() if pairs else ids):
        if not offset<=i<=last:continue
        a,y=decode(i)
        im=cv2.resize(a,(384,216),interpolation=cv2.INTER_AREA)
        cv2.putText(im,'%.2fs'%(i/24),(6,18),cv2.FONT_HERSHEY_SIMPLEX,.48,(98,219,240),1,cv2.LINE_AA)
        sheet.append(im)
        if i in (2052,2069,2078,2085):
            bright=np.count_nonzero(y>100)
            print(i,'stellar pixels over 100 / 255',bright,'rms contrast',round(float(y.std()),2),flush=True)
            assert bright>300
        if i in (2365,2379,2389,2404,2417):
            fg,bg=np.mean(y[target]),np.mean(y[surround])
            print(i,'God is love. Mean Y for text and adjacent background',round(float(fg),1),round(float(bg),1),flush=True)
            assert fg>180 and fg-bg>100
    if sheet:
        while len(sheet)%4:sheet.append(np.zeros_like(sheet[0]))
        pic=np.vstack([np.hstack(sheet[t:t+4]) for t in range(0,len(sheet),4)])
        name='camera-review.jpg' if (offset,last)==(FIRST,LAST) else 'range-%d-%d.jpg'%(offset,last)
        cv2.imwrite(name,pic,[cv2.IMWRITE_JPEG_QUALITY,94])
    # Estimate actual radial changes from successive encoded frames. The
    # central caption is excluded. Compare a range of independent scales.
    size=(640,360)
    gx,gy=np.meshgrid(np.arange(640,dtype='f')-319.5,np.arange(360,dtype='f')-179.5)
    def mini(y):return cv2.resize(y,size,interpolation=cv2.INTER_AREA)
    for i in (() if pairs else (2049,2089,2119,2286)):
        if not offset<=i<last:continue
        previous=mini(decode(i,False)[1]);current=mini(decode(i+1,False)[1])
        jump=abs(float(current.mean()-previous.mean()))
        delta=float(np.abs(current-previous).mean())
        print(i,'to',i+1,'mean luminance change',round(jump,4),'mean absolute pixel change',round(delta,4),flush=True)
        assert jump<5.0 and delta<20.
    def outline(q):
        # At the limit of resolution, trace the actual sphere edge. Matching
        # wisps of gas as they become unresolved underestimates its radius.
        z=np.int32(np.hypot(gx,gy)*2).ravel()
        profile=np.bincount(z,weights=q.ravel())/np.maximum(1,np.bincount(z))
        curve=cv2.GaussianBlur(profile[None,:],(15,1),2.4).ravel()
        threshold=(np.median(curve[94:150])+np.median(curve[-115:]))*.5
        k=np.where(curve>threshold)[0][-1]
        return .5*(k+(curve[k]-threshold)/(curve[k]-curve[k+1]))
    for i in (pairs or (2159,2173,2202,2256,2312,2338,2364,2389,2403,2417,2439,2451)):
        if not offset<=i<last:continue
        a=mini(decode(i,False)[1]);b=mini(decode(i+1,False)[1])
        r=10**float(logwidth(i)-logwidth(i+1))
        if i in (2439,2451):
            observed=outline(b)/outline(a)
            print(i,'observed sphere-edge scale and designed scale',round(observed,5),round(r,5),flush=True)
            assert abs(observed-r)<.01
            continue
        keep=(np.abs(gx)<269)&(np.abs(gy)<152)&((np.abs(gx)>94)|(np.abs(gy)>25))
        if i>2140 and i<2240:keep&=gy<120
        def loss(scale):
            scale=np.float32(scale)
            u=cv2.remap(a,gx/scale+np.float32(319.5),gy/scale+np.float32(179.5),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            return float(np.mean(np.abs(u-b)[keep]))
        # While the local group disappears, most detected sources are far
        # behind the focus plane. Their true perspective motion is slower.
        depth_field=22.3<float(logwidth(i))<23.5
        bounds=(r-.036,1.005) if depth_field else (r-.017,r+.017)
        fit=minimize_scalar(loss,bounds=bounds,method='bounded',options={'xatol':.0002})
        name='distant-group scale and focus-plane scale' if depth_field else 'observed and designed scale'
        print(i,name,round(fit.x,5),round(r,5),'residual before and after scaling',round(loss(1),3),round(fit.fun,3),flush=True)
    f.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('movie',type=Path);p.add_argument('--first',type=int,default=FIRST)
    p.add_argument('--last',type=int,default=LAST)
    p.add_argument('--pairs',type=int,nargs='+',default=())
    a=p.parse_args();assess(a.movie,a.first,a.last,a.pairs)
