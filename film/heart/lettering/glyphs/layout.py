"""A small read-only adapter for the two character packs. Only NumPy required."""
from __future__ import annotations

from pathlib import Path

import numpy as np


class Letters:
    def __init__(self,path):
        with np.load(Path(path),allow_pickle=False) as archive:
            self.data = dict(archive)
        self.index = {str(ch):j for j,ch in enumerate(self.data['chars'])}

    def pens(self,text,track=0.):
        p = self.data
        if not text:
            return np.array([]),0.
        unsupported = set(text)-set(self.index)
        if unsupported:
            raise ValueError(f'Unsupported codepoints {sorted(ord(c) for c in unsupported)}')
        keys = np.array([self.index[c] for c in text])
        steps = p['advance'][keys].astype('f8')
        steps[:-1] += p['kern'][keys[:-1],keys[1:]]+track
        pens = np.cumsum(np.r_[0.,steps])
        return pens[:-1],float(pens[-1])

    def shape(self,ch):
        p = self.data
        j = self.index[ch]
        i,k = p['first_v'][j:j+2]
        a,b = p['first_f'][j:j+2]
        return p['v'][i:k],p['f'][a:b]-i,p['n'][a:b],p['kind'][a:b]

    def word(self,text,track=0.,center=True):
        """Yield character, translated points, triangle indices, corner normals, zone."""
        offsets,width = self.pens(text,track)
        for ch,pen in zip(text,offsets):
            if ch==' ':
                continue
            v,f,n,zones = self.shape(ch)
            positioned = v.copy()
            positioned[:,0] += pen-(width*.5 if center else 0.)
            yield ch,positioned,f,n,zones
