"""Match the annotated film frames to exact master presentation timestamps."""
from argparse import ArgumentParser
from fractions import Fraction
from hashlib import file_digest
import json
from pathlib import Path

import av
import cv2


BEFORE = [1462,1558,1643,1692,1818,1912,3258,3633,3731]
EXTRA = [319,717,1192,1230,1231,1296,1364,1492,1692,1704,1818,1912,1925,1997,
         2004,2232,2288,2471,2576,2804,2952,3004,3068,3203,3258,3408,3512,
         3596,3661,3670,3730,3732,3743,3799,3840,3883]


def sha(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def store(film,folder,points,label):
    with av.open(str(film)) as inp:
        st=inp.streams.video[0]
        st.codec_context.thread_count=1
        if (st.frames!=3888 or st.average_rate!=24 or st.codec_context.width!=1920 or st.codec_context.height!=1080
                or st.codec_context.pix_fmt!='yuv420p10le'):
            raise ValueError('Use the 3888 picture, 24 fps, 10-bit original')
        decode=None
        previous=-100
        for i in sorted(set(points)):
            q=Fraction(i,24)/st.time_base
            if q.denominator!=1:
                raise ValueError(('Unexpected rounding',i))
            if i>previous+45:
                inp.seek(int(q),stream=st,backward=True)
                decode=inp.decode(st)
            f=next(f for f in decode if f.pts>=q)
            if f.pts!=q:
                raise ValueError(('Missing picture',i))
            pic=f.to_ndarray(format='bgr24',src_colorspace='ITU709')
            path=folder/(label+'%05d.jpg'%i)
            if not cv2.imwrite(str(path),pic,[cv2.IMWRITE_JPEG_QUALITY,96]):
                raise OSError(path)
            previous=i


def capture(master,previous,book,out,receipts=None,proof=False):
    record=json.loads(book.read_text())
    if bool(record['proof'])!=proof:
        raise ValueError('Keep study records separate from joined film records')
    request=set(EXTRA)
    for r in record['designs']:
        request.update(r['frames'])
    cv2.setNumThreads(1)
    source,base=sha(master),sha(previous)
    if not proof:
        release=json.loads(receipts.read_text())
        if (release['mode']!='release' or release['master']!=source or
                release['source']!=base or release['frames']!=3888 or source==base):
            raise ValueError('Master identity did not match the two editions')
    out.mkdir(parents=True,exist_ok=False)
    store(master,out,request,'')
    store(previous,out,BEFORE,'before')
    receipt=dict(proof=proof,master=source,base=base,book=sha(book),
                 now=sorted(request),then=BEFORE,
                 frames={p.name:sha(p) for p in sorted(out.glob('*.jpg'))})
    (out/'images.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(len(request),'frame clocks and',len(BEFORE),'comparisons',flush=True)


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    for item in ('master','previous','book','out'):
        ap.add_argument(item,type=Path)
    group=ap.add_mutually_exclusive_group(required=True)
    group.add_argument('--proof',action='store_true')
    group.add_argument('--receipts',type=Path)
    capture(**vars(ap.parse_args()))
