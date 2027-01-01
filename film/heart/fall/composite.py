"""Composite the rendered macro lens over the moving, defocused background."""
from functools import lru_cache
from pathlib import Path
import os
import cv2
import numpy as np

from recut.look import smooth

FIRST = 3528
LAST_OVERLAP = 3539
END = 3888
FOLDER = Path(os.environ.get('ONE_PETAL_WORK','.'))/'fall/plates'
cv2.setNumThreads(1)


@lru_cache(4)
def surround(w,h):
    """Dark rose velvet and the glow of morning over the building."""
    yy,xx = np.ogrid[:h,:w]
    x=(xx.astype('f4')+.5)/w
    y=(yy.astype('f4')+.5)/h
    d=(x-.62)**2+((y-.47)*.5625)**2
    cup=np.exp(-d/.11)
    night=np.float32([14.,9.,18.])+cup[...,None]*np.float32([17.,7.,30.])
    dawn=np.exp(-(((x-.87)*.94)**2+((y-.2)*.73)**2)*2.55)
    return np.uint16(night*257),dawn.astype('f4')


def compose(i,church,original=None,folder=FOLDER):
    """Return the final display picture. All inputs are 16-bit BGR.

    i is the absolute frame on the 162 s clock. The camera and optical blur
    of the church belong to the background. Keep type above this pass.
    The short leading overlap takes recut.return_home.bloom(i-912) as
    original, before the earlier church transition was applied.
    """
    assert FIRST <= i < END
    assert church.dtype==np.uint16 and church.shape[2]==3
    if i==FIRST:
        if original is None:
            raise ValueError('Need the opening lamp exposure')
        return original
    path=Path(folder)/('%05d.png'%i)
    fg=cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
    if fg is None:
        raise FileNotFoundError(path)
    h,w=church.shape[:2]
    assert fg.shape==(h,w,4) and fg.dtype==np.uint16
    t=i/24.
    bg=church
    if t<149.81:
        night,dawn=surround(w,h)
        f=smooth(t,147.26,149.81)
        rise=f+(.94*dawn-.32)*f*(1.-f)
        bg=cv2.blendLinear(night.astype('f4'),bg.astype('f4'),1.-rise,rise)
        # The window of the lens briefly holds warm scattered light. It
        # clears before the people and parked vehicles resolve.
        warm=4.*f*(1.-f)*.11*dawn[...,None]
        bg=np.uint16(bg+(np.float32([40930.,54435.,64020.])-bg)*warm+.5)
    # The fixture is already premultiplied by its coverage. Only one
    # foreground silhouette participates in this exposure.
    coverage=fg[...,3].astype('f4')/65535.
    fill=cv2.multiply(bg,cv2.merge([1.-coverage]*3),dtype=cv2.CV_16U)
    shot=cv2.add(fg[:,:,:3],fill)
    if i<=LAST_OVERLAP:
        if original is None:
            raise ValueError('Missing preceding flower exposure')
        assert original.dtype==np.uint16 and original.shape==shot.shape
        amount=smooth(t,147.,147.5)
        return cv2.addWeighted(original,1.-amount,shot,amount,0.)
    return shot
