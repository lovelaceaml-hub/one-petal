"""Replay full-speed inspection loops and assert every mask boundary."""
from pathlib import Path
import argparse
import json
import hashlib
import os
import subprocess
import zipfile

import av
import cv2
import numpy as np
if __package__:
    from .bake import ROI, BOX, WINDOWS, frames, opacity, print_layers, gray, blur, u8
    from .clean import active, patch, restore
else:
    from bake import ROI, BOX, WINDOWS, frames, opacity, print_layers, gray, blur, u8
    from clean import active, patch, restore


def motion_diagram(report,output):
    # Time runs down each strip. A retained fixed letter would form a column.
    strips=[]
    for name,(start,end) in zip(('pigment','facade'),WINDOWS):
        with av.open(str(report/(name+'.mp4'))) as movie:
            st=movie.streams.video[0]
            st.codec_context.thread_count=1
            assert str(st.average_rate)=='24/1'
            sequence=[q.reformat(format='bgr24',src_colorspace='ITU709').to_ndarray()
                      for q in movie.decode(st)]
        assert len(sequence)==end-start+6
        crop=np.asarray(sequence,dtype='f4')
        del sequence
        steps=np.abs(np.diff(crop,axis=0)).mean(axis=(1,2,3))
        assert steps.min()>0.
        output[name]['summary'].update(decoded_loop_frames=len(crop),
                          minimum_loop_change=round(float(steps.min()),4))
        for k in (107,131,155):
            scan=crop[:,k-1:k+2,121:711].mean(axis=1)
            strips.append(cv2.resize(scan,(590,154)))
        avg=crop[:,68:181,121:711].mean(axis=0)
        strips.append((avg-blur(avg,2.5))*8+127)
        del crop
    assert cv2.imwrite(str(report/'motion.jpg'),u8(np.vstack(strips)),[cv2.IMWRITE_JPEG_QUALITY,97])


def review(master,archive,report):
    os.environ['ONE_PETAL_CLEAN']=str(archive.resolve())
    report.mkdir(exist_ok=True,parents=True)
    with zipfile.ZipFile(archive) as z:
        assert not z.testzip()
        known=set(z.namelist())
    labels={f'{i:04}.png' for low,high in WINDOWS for i in range(low,high)}
    assert known==labels
    for i in range(600):
        assert active(i)==bool(opacity(i))
    output={'cache_sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}
    x,y,w,h=BOX
    for shot,(low,high) in zip(('pigment','facade'),WINDOWS):
        args=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo',
            '-pixel_format','bgr24','-video_size',f'{w}x{h}','-framerate','24','-i','pipe:0',
            '-an','-filter_threads','1','-vf','scale=out_color_matrix=bt709,format=yuv420p',
            '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','libx264',
            '-threads','1','-crf','13','-preset','fast',str(report/(shot+'.mp4'))]
        alpha,_=print_layers(shot=='pigment')
        samples=[]
        comparisons=[]
        details=[]
        moving=[]
        previous=None
        marked=set(np.round(np.linspace(low,high-1,12)).astype(int))
        with subprocess.Popen(args,stdin=subprocess.PIPE) as enc:
            for i,frame in frames(master,low-3,high+3):
                base=u8(frame.astype('f4')/257)
                base.setflags(write=False)
                new=restore(i,base)
                if active(i):
                    color,region=patch(i)
                    delta=np.any(new!=base,axis=2)
                    assert not delta[:y].any() and not delta[y+h:].any()
                    assert not delta[:, :x].any() and not delta[:,x+w:].any()
                    assert not delta[ROI][~region].any()
                    assert np.array_equal(new[ROI][region],color[region])
                    assert region.any() and delta.any()
                    if shot=='pigment':
                        assert not delta[944:].any()
                    lo,le=np.nonzero(region)
                    tight=[int(le.min()+x),int(lo.min()+y),int(le.max()+x),int(lo.max()+y)]
                    tile=new[ROI].astype('f4')
                    lum=gray(tile)
                    hf=lum-blur(lum,2.5)
                    corr=np.corrcoef(hf.ravel(),alpha.ravel())[0,1]
                    curr=gray(tile[80:180,110:720])
                    motion=None if previous is None else float(np.mean(abs(curr-previous)))
                    previous=curr
                    if motion is not None:
                        assert motion>0.
                        moving.append(motion)
                    details.append(dict(frame=i,changed=int(delta.sum()),bbox=tight,
                            alpha_hf_corr=round(float(corr),5),motion=motion))
                    if i in (17,47,65,490,500,527):
                        before=base[ROI][65:185,130:700].copy()
                        after=new[ROI][65:185,130:700].copy()
                        row=np.hstack([before,after])
                        caption=np.full((29,row.shape[1],3),(38,28,27),'u1')
                        for label,offset in [(f'FRAME  {i:04}    /    ORIGINAL',8),('RESTORED PLATE',578)]:
                            cv2.putText(caption,label,(offset,19),cv2.FONT_HERSHEY_DUPLEX,.45,(226,219,249),1,cv2.LINE_AA)
                        comparisons.extend([caption,row])
                    if i in marked:
                        q=new[ROI][65:185,130:700].copy()
                        cv2.putText(q,str(i),(2,14),cv2.FONT_HERSHEY_DUPLEX,.41,(255,245,225),1,cv2.LINE_AA)
                        samples.append(q)
                else:
                    assert new is base
                enc.stdin.write(new[ROI].tobytes())
            enc.stdin.close()
        assert not enc.returncode
        sheet=np.vstack([np.hstack(samples[u:u+2]) for u in range(0,len(samples),2)])
        assert cv2.imwrite(str(report/(shot+'.jpg')),sheet,[cv2.IMWRITE_JPEG_QUALITY,97])
        assert cv2.imwrite(str(report/(shot+'-comparison.jpg')),np.vstack(comparisons),[cv2.IMWRITE_JPEG_QUALITY,97])
        summary=dict(count=len(details),maximum_abs_corr=round(max(abs(d['alpha_hf_corr']) for d in details),5),
                     min_motion=round(min(moving),3),max_motion=round(max(moving),3),
                     changed_range=[min(d['changed'] for d in details),max(d['changed'] for d in details)])
        print(shot,summary)
        output[shot]={'summary':summary,'frames':details}
    motion_diagram(report,output)
    (report/'verification.json').write_text(json.dumps(output,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('master',type=Path)
    p.add_argument('archive',type=Path)
    p.add_argument('report',type=Path)
    args=p.parse_args()
    review(args.master,args.archive,args.report)
