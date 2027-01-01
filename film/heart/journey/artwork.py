"""Save and verify 16-bit Journey artwork before picture compression."""
from argparse import ArgumentParser
from contextlib import closing
from hashlib import sha256,file_digest
from pathlib import Path
import json
import os
import tempfile

import cv2
import numpy as np

PICKS={
    'base':{'01 - Temple':None,'08 - Church entrance':None,'09 - Galaxy':None},
    'route':{'02 - Over the Great Wall':705,'03 - Giza':857,'04 - Paris':1034,
             '04b - At sea':1252},
    'cities':{'05 - Liberty Island':1462,'06 - The Hudson':1558,'06b - Lower Manhattan':1643,
              '06c - A reflection':1692,'07 - Las Vegas Boulevard':1818,
              '07b - The fountains':1912},
    'heart':{'10 - Heart':3258},
    'return':{'11 - Arrivals':3633,'11b - First contact':3731,'12 - Blossom':3887},
}


def sha(path):
    with path.open('rb') as fp:
        return file_digest(fp,'sha256').hexdigest()


def check(pic):
    if (pic is None or pic.dtype!=np.uint16 or pic.shape!=(1080,1920,3)
            or pic.max()<1024):
        raise ValueError('Use full-range, 16-bit RGB prints')
    return sha256(np.ascontiguousarray(pic)).hexdigest()


def save(folder,k,pic):
    check(pic)
    dst=folder/(k+'.png')
    if not dst.is_file():
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            path=Path(tmp)/'picture.png'
            if not cv2.imwrite(str(path),pic,[cv2.IMWRITE_PNG_COMPRESSION,4]):
                raise OSError('Could not save artwork')
            os.link(path,dst)
    copy=cv2.imread(str(dst),cv2.IMREAD_UNCHANGED)
    if check(pic)!=check(copy):
        raise ValueError(('Image changed',k))
    print(k,sha(dst),flush=True)


def originals(west):
    source=west/'Finishing'/'Checksums.txt'
    hashes={s[66:]:s[:64] for s in source.read_text().splitlines() if s}
    for k in PICKS['base']:
        rel='Stills/'+k+'.png'
        p=west/rel
        if sha(p)!=hashes[rel]:
            raise ValueError(('Incorrect original',rel))
        yield k,p


def expose(west,group,threads):
    if group=='base':
        for k,path in originals(west):
            yield k,cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
        return
    if group=='return':
        from heart.journey.arrivals.finish import pictures
        targets={f:k for k,f in PICKS[group].items()}
        for i,pic,_ in pictures(list(targets),threads):
            yield targets[i],pic
        return
    from recut.picture import Reader
    from heart.journey import pollen
    with closing(Reader(west/'One Petal - West Master.mp4')) as old:
        if group=='route':
            for k,i in PICKS[group].items():
                yield k,pollen.expose(old(i).copy(),i)
        elif group=='cities':
            from heart.journey import fold,optics
            with closing(fold.Flight()) as lens:
                for k,i in PICKS[group].items():
                    yield k,pollen.expose(optics.make(i,old,lens),i)
        elif group=='heart':
            from heart.journey import heartlight as h
            lens=h.Heart(1920,1080)
            for k,i in PICKS[group].items():
                yield k,h.frame(lens,i,old)
        else:
            raise ValueError(group)


def verify(west,folder,reels,receipt):
    """
    Compare reopened pixel arrays with the encoder's actual input.
    Retained location stills use the earlier checked library as reference.
    """
    from heart.journey.release import REELS,path_for
    if receipt.exists():
        raise FileExistsError(receipt)
    originals_by_name=dict(originals(west))
    results=[]
    for group,rows in PICKS.items():
        for name,i in rows.items():
            p=folder/(name+'.png')
            raw=check(cv2.imread(str(p),cv2.IMREAD_UNCHANGED))
            file=sha(p)
            if i is None:
                expected=check(cv2.imread(str(originals_by_name[name]),cv2.IMREAD_UNCHANGED))
                basis='West still by source pixels'
            else:
                a=next(a for a,b in REELS if a<=i<b)
                spec=json.loads(path_for(reels,a).with_suffix('.checks.json').read_text())
                row=spec['pictures'][i-a]
                if row['frame']!=i:
                    raise ValueError('Reel index mismatch')
                expected=row['bgr48le_sha256']
                basis='Journey encoder input'
            if raw!=expected:
                raise ValueError(('Pixels not from this print',name,i))
            results.append(dict(file=p.name,group=group,frame=i,source=basis,
                                sha256=file,bgr48le_sha256=raw))
    if set(x.name for x in folder.glob('*.png'))!={r['file'] for r in results}:
        raise ValueError('Unexpected stills')
    with receipt.open('x') as fp:
        json.dump(results,fp,indent=2)
        fp.write('\n')
    print('Verified',len(results),'full-range pictures')


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('west',type=Path)
    ap.add_argument('folder',type=Path)
    ap.add_argument('group',choices=[*PICKS,'check'])
    ap.add_argument('--threads',type=int,default=1)
    ap.add_argument('--reels',type=Path)
    ap.add_argument('--receipt',type=Path)
    args=ap.parse_args()
    code=Path(__file__).resolve().parents[3]
    if args.folder.resolve().is_relative_to(code) or args.threads<1:
        ap.error('Use private storage and a positive thread count')
    cv2.setNumThreads(1)
    if args.group=='check':
        if not args.reels or not args.receipt or args.receipt.resolve().is_relative_to(code):
            ap.error('Supply --reels and a new private --receipt')
        verify(args.west,args.folder,args.reels,args.receipt)
    else:
        args.folder.mkdir(parents=True,exist_ok=True)
        for k,pic in expose(args.west,args.group,args.threads):
            save(args.folder,k,pic)
