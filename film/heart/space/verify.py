"""Inspect the encoded cut. All image measurements are from the 10-bit Y plane."""
from pathlib import Path
import argparse,cv2,numpy as np,av,spec
from recut import timing as daylight
from recut.space.compare_ends import luma
from flight_curve import FIRST,LAST,logwidth,nucleus,pan
from test_motion import check as check_path
cv2.setNumThreads(1)
def ends(master,movie):
    before=luma(master,1486,4)
    opening=luma(movie,0,3)
    point=luma(master,1710,1)[0]
    closing=luma(movie,LAST-FIRST,1)[0]
    for name,a,b in (('opening',before[2],opening[0]),('point',point,closing)):
        delta=np.abs(a-b)
        print(name,'error in 10-bit levels, mean and p99.99',delta.mean(),np.percentile(delta,99.99))
        assert delta.mean()<.32
    # The final two samples of the incoming picture clock carry over from
    # the previous cut. Measure the first four steps across that boundary.
    lead=[]
    for j in (2014,2015):
        t=daylight.source(j)-1486
        i=int(t);s=t-i
        lead.append(cv2.addWeighted(before[i],1.-s,before[i+1],s,0))
    lead.extend(opening)
    print('Pre-grade mean steps at the Sun',*[float(np.mean(np.abs(a-b))) for a,b in zip(lead,lead[1:])])
def check_heart(y,frame):
    radius=.5*1920*spec.SPHERE_D/10**logwidth(frame)
    def box(dx,dy):
        x,y0=round(960+dx*radius),round(540-dy*radius)
        k=int(.045*radius)
        return float(y[y0-k:y0+k,x-k:x+k].mean())
    light=min(box(-.5,.69),box(.5,.69),box(0,-.72))
    open_sky=max(box(0,.70),box(-.62,-.68),box(.62,-.68))
    bed=y[464:572,695:1225]
    print('Heart',frame,'faintest lobe or tip, sky at notch and flanks, title area',round(light,1),round(open_sky,1),round(float(bed.mean()),1))
    assert light-open_sky>48 and bed.mean()<92
def camera(frame):
    q=logwidth(frame)
    p=pan(q)
    x=nucleus(q,p)/3
    size=10**q/3.0857e19/(2*np.tan(np.deg2rad(28)))+1.11415948*(1-p)
    return np.float32(319.5+x),np.float32(179.5-x*.66348663/8.07656092),size
def core_offset(y,i):
    # The center of the luminous bar can lie a couple of pixels off the
    # geometric axis. Measure only after the entire nucleus has entered.
    x0,y0,_=camera(i)
    x0,y0=(x0+.5)*3,(y0+.5)*3
    x=np.arange(round(x0)-170,round(x0)+170)
    y1=np.arange(round(y0)-170,round(y0)+170)
    power=np.maximum(y[np.ix_(y1,x)]-220,0)**2
    assert power.sum()>0
    center=np.sum(power.sum(0)*(x+.5))/power.sum()
    return float(center-x0)
def scan(movie,first=FIRST,last=LAST):
    """Inspect inclusive film frames, even when the file contains later frames."""
    if not FIRST<=first<last<=LAST:
        raise ValueError('Expected at least two frames within the pullback')
    gx,gy=np.meshgrid(np.arange(640,dtype='f'),np.arange(360,dtype='f'))
    with av.open(str(movie)) as video:
        v=video.streams.video[0];v.codec_context.thread_count=1
        assert v.codec_context.width==1920 and v.codec_context.height==1080
        assert v.average_rate==24 and v.codec_context.format.name=='yuv444p10le'
        quality=[];web=[];means=[];steps=[];marks=[];centers=[]
        previous=None
        if first>FIRST:
            video.seek(int((first-FIRST)/24/v.time_base),stream=v,backward=True)
        for frame in video.decode(v):
            i=FIRST+round(float(frame.time)*24)
            if i<first:continue
            assert i==first+len(means)
            assert abs(float(frame.time)-(i-FIRST)/24)<.00051 and frame.key_frame
            y=np.frombuffer(frame.planes[0],'<u2').reshape(1080,-1)[:,:1920]
            y=(y.astype('f')-64)*np.float32(255/876)
            means.append(float(y.mean()))
            tiny=cv2.resize(y,(640,360),interpolation=cv2.INTER_AREA)
            if previous is not None:
                diff=float(np.mean(np.abs(tiny-previous)))
                steps.append(diff)
                if 2896<=i<=3024 or 3140<=i<=3232:
                    x0,y0,d0=camera(i-1)
                    x1,y1,d1=camera(i)
                    ratio=np.float32(d1/d0)
                    warped=cv2.remap(previous,(gx-x1)*ratio+x0,(gy-y1)*ratio+y0,
                                     cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
                    # Exclude the scale legend and newly entering light.
                    region=np.s_[21:306,45:-45]
                    residual=float(np.mean(np.abs(warped-tiny)[region]))
                    still=float(np.mean(np.abs(previous-tiny)[region]))
                    # Compare the moving web in its own coordinates. A static
                    # pixel can alternate between empty sky and a bright knot
                    # at this speed even under an exact radial dolly.
                    group=quality if i<=3024 else web
                    group.append(residual/max(1.e-8,still))
                if i in (FIRST+1,2776,2796,2812,2916,2924,2952,3000,3108,3209,3218,3240,3264,3288,3312,3372,LAST):
                    print(i,'mean adjacent change, absolute pixel change',round(means[-1]-means[-2],4),round(diff,4))
            if i in (2776,2796,2812):
                stars=int((y>100).sum());print('Stars',i,'pixels above 100',stars)
                assert stars>300
            if i in range(2928,3037,12):centers.append(core_offset(y,i))
            if i in (3240,3264,3290):check_heart(y,i)
            if i==last or i%24==0 or i in (2916,2924,2936,2976,3208,3216,3220,3228,3236,3244,3276,3300,3336,3372,LAST):
                bgr=frame.to_ndarray(format='bgr24')
                im=cv2.resize(bgr,(352,198),interpolation=cv2.INTER_AREA)
                cv2.putText(im,'%.2f s'%(i/24),(6,19),cv2.FONT_HERSHEY_SIMPLEX,.43,(150,220,250),1,cv2.LINE_AA)
                marks.append(im)
            previous=tiny
            if i==last:break
        assert len(means)==last-first+1
    while len(marks)%4:marks.append(np.zeros_like(marks[-1]))
    sheet=np.vstack([np.hstack(marks[j:j+4]) for j in range(0,len(marks),4)])
    cv2.imwrite('camera-review.jpg',sheet,[1,95])
    delta=np.abs(np.diff(means))
    print('Frames checked',len(means),'max change of average Y',delta.max(),'at',first+delta.argmax()+1)
    print('Max mean absolute change in 640 by 360 sample',max(steps),'at',first+np.argmax(steps)+1)
    if first<=2896 and last>=3024:
        reveal=delta[2896-first:3024-first]
        print('Largest step in average Y over galaxy reveal',reveal.max())
        assert reveal.max()<1.9
    if centers:
        print('Largest projected nucleus alignment error in pixels',max(abs(x) for x in centers))
        assert max(abs(x) for x in centers)<7
    if quality:
        print('Ratio of residual to unregistered signal from original camera transform, median and p95',np.percentile(quality,[50,95]))
        assert np.percentile(quality,95)<.72
    if web:
        print('Web residual divided by fixed-pixel change, median and p95',np.percentile(web,[50,95]))
        assert np.percentile(web,95)<.85
    if first<3024:assert max(steps[:3024-first])<18
    assert np.isfinite(steps).all() and delta.max()<6.
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('master',type=Path)
    p.add_argument('movie',type=Path)
    p.add_argument('--first',type=int,default=FIRST)
    p.add_argument('--last',type=int,default=LAST)
    a=p.parse_args()
    check_path()
    if a.last==LAST:ends(a.master,a.movie)
    assert FIRST<=a.first<a.last<=LAST
    scan(a.movie,a.first,a.last)
