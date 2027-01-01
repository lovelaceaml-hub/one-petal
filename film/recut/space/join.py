"""Lossless join with an exact 24 fps time base. Validate frame count and colour tags."""
from pathlib import Path
import json,os,subprocess,sys
import numpy as np
from flight_curve import FIRST,LAST
def probe(path):
    q=['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=codec_name,width,height,color_range,color_space,color_transfer,color_primaries,r_frame_rate,pix_fmt:packet=pts_time,flags','-of','json',str(path)]
    info=json.loads(subprocess.check_output(q))
    return info['streams'][0],info['packets']
def join(paths,dest):
    pathlist=Path('order.ffconcat')
    next_frame=FIRST
    with pathlist.open('wt') as manifest:
        print('ffconcat version 1.0',file=manifest)
        for p in paths:
            stats=np.loadtxt(p.with_suffix('.csv'),delimiter=',',skiprows=1,ndmin=2)
            n=len(stats)
            assert all(stats[:,0]==np.arange(next_frame,next_frame+n))
            assert p.is_file() and p.resolve().parent==pathlist.resolve().parent
            assert p.stem.replace('-','').replace('_','').isalnum()
            print('file '+p.name,file=manifest)
            print('duration %.12f'%(n/24),file=manifest)
            next_frame+=n
    assert next_frame==LAST+1
    # Record the stream metadata explicitly also on FFmpeg builds where Matroska
    # drops the FFV1 transfer function on its first pass.
    cmd=['ffmpeg','-y','-nostdin','-v','error','-f','concat','-safe','1','-i',str(pathlist),'-map','0:v:0','-an','-c:v','copy',
         '-bsf:v','setts=pts=round(N*1000/24):dts=round(N*1000/24):duration=round((N+1)*1000/24)-round(N*1000/24)',
         '-colorspace','bt709','-color_range','tv','-color_trc','bt709','-color_primaries','bt709',str(dest)]
    subprocess.run(cmd,check=True)
    stream,packets=probe(dest)
    assert len(packets)==LAST-FIRST+1
    assert all(pkt['flags'].startswith('K') for pkt in packets)
    pts=np.array([float(pkt['pts_time']) for pkt in packets])
    assert np.max(np.abs(pts-np.arange(len(pts))/24))<.00051
    assert stream['codec_name']=='ffv1' and stream['pix_fmt']=='yuv444p10le'
    assert stream['width']==1920 and stream['height']==1080 and stream['r_frame_rate']=='24/1'
    assert stream['color_range']=='tv' and all(stream['color_'+v]=='bt709' for v in ('space','primaries','transfer'))
    print(len(packets),'independent frames',stream)
if __name__=='__main__':
    parts=[Path(p) for p in sys.argv[1:]] or [Path('local.mkv'),Path('stars.mkv'),Path('core.mkv'),Path('spirals.mkv'),Path('near-verse.mkv')]
    join(parts,Path('pullback.mkv'))
