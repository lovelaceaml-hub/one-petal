"""Opening and closing pictures are retained from the master for continuity."""
from pathlib import Path
import subprocess,sys,os,numpy as np,cv2
src=sys.argv[1]
d=Path('anchors');d.mkdir(exist_ok=True)
cv2.setNumThreads(1)
for first,last in ((1488,1505),(1710,1710)):
    cmd=['ffmpeg','-nostdin','-v','error','-ss','%.12f'%(first/24),'-threads','1','-i',src,'-map','0:v:0','-filter_threads','1','-frames:v',str(last-first+1),'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int,format=rgb48le','-f','rawvideo','-']
    proc=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    for f in range(first,last+1):
        buf=proc.stdout.read(1920*1080*6)
        q=np.frombuffer(buf,'<u2').reshape(1080,1920,3)
        # 12 bits suffice for this 10-bit master, without re-encoding the original.
        assert cv2.imwrite(str(d/('%d.png'%f)),q>>4,[cv2.IMWRITE_PNG_COMPRESSION,2])
    assert not proc.stdout.read(1) and proc.wait()==0
