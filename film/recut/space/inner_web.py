"""Recover the previously rendered inner-web rays from the verified Blender cut only.
The title that originally began in picture 1626 is still under 14 percent opacity by 1629.
Invert its known 2D alpha at the edge of the dissolve, then retitle the new timeline.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter,ImageFont
import cv2,os,sys,numpy as np,subprocess
import spec
cv2.setNumThreads(1)
W,H=1920,1080; SS=2
a0,b0,_,line=spec.TEXT[6]
fpath=Path(spec.__file__).parent/'assets/fonts/InterDisplay-Light.otf'
font=ImageFont.truetype(str(fpath),104*SS)
im=Image.new('L',(W*SS,H*SS),0)
ImageDraw.Draw(im).text((.50*W*SS,.52*H*SS),line,255,font=font,anchor='ms')
im=im.resize((W,H),Image.LANCZOS)
alpha=np.asarray(im,np.float32)/255.
shadow=.55*np.clip(np.asarray(im.filter(ImageFilter.GaussianBlur(26)),np.float32)/255*2.4+np.asarray(im.filter(ImageFilter.GaussianBlur(5)),np.float32)/255*.9,0,1)
# The user's saved master is the one with the original Blender emitters.
p=Path('numeric');p.mkdir(exist_ok=True)
f0,stop=1599,1630
cmd=['ffmpeg','-nostdin','-v','error','-ss','%.12f'%(f0/24),'-threads','1','-i',sys.argv[1],'-map','0:v:0','-filter_threads','1','-frames:v',str(stop-f0),'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int,format=rgb48le','-f','rawvideo','-']
proc=subprocess.Popen(cmd,stdout=subprocess.PIPE)
for i in range(f0,stop):
    buf=proc.stdout.read(W*H*6)
    q=np.frombuffer(buf,'<u2').reshape(H,W,3).astype('f')/257.
    k=float(spec.smooth(i/24,a0,a0+.45))
    assert k<.14
    if k>.002:
        a=k*alpha[:,:,None]
        q=(q-a*np.array([255,250,244],'f'))/((1-a)*(1-shadow[:,:,None]*k))
    # Stored as RGB rows for native random access.
    buf=np.clip(q+.5,0,255).astype('u1');print(i,'mean',round(float(q.mean()),3),flush=True)
    assert cv2.imwrite(str(p/('%05d.png'%i)),buf[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
assert proc.wait()==0
