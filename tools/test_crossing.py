"""The daylight clock and the isolated high-speed camera samples."""
from pathlib import Path
import tempfile,os,tarfile
import numpy as np
from PIL import Image
import crossing as c
import kit

def run():
    c.estimate()
    assert np.all(np.diff([c.timing.source(x) for x in range(2017)])>0)
    assert all(len(c.frames(x))==3 for x in range(40))
    for x in (-1,40):
        try:c.frames(x)
        except ValueError:pass
        else:raise AssertionError('Unexpected worker index')
    # Artificial images only. The output cannot go to the online store.
    class Local:
        def list(self):return {}
        def put(self,f):
            self.pack=Path(f).name
            with tarfile.open(f) as tar:
                assert tar.getnames()==['01008.png','01048.png','01088.png']
    old=kit.frame_store
    try:
        store=Local()
        kit.frame_store=lambda *a:store
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            for i in c.frames(0):
                Image.new('RGB',(1920,1080),(67,90,110)).save(tmp/('%05d.png'%i))
            c.store(c.frames(0),tmp)
            assert kit.frames_in(kit.PIECE.fullmatch(store.pack))==c.frames(0)
            assert kit.finished({store.pack:0},'world','any')=={}
    finally:kit.frame_store=old
    print('Time map, bounds, sample allocation and independent archive verified')

if __name__=='__main__':run()
