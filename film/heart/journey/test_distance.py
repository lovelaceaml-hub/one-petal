"""Test the depth correction and detect stale foreground exposures."""
from pathlib import Path
import os
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
from unittest.mock import patch,Mock

import numpy as np

os.environ.setdefault('ONE_PETAL_WORK','.')
from heart.journey import fold
from heart.journey.strip import distance as air


class Depth(TestCase):
    def test_range(self):
        raw=np.float32([0,162,299,300,320,500,630,900,1180,4050,5700])
        field=np.tile(raw,(4,3,1))
        w=air.weight(field)
        self.assertEqual(w.shape,(3,len(raw)))
        self.assertTrue(np.all(w[:,0:4]==0.))
        self.assertTrue(np.all(np.diff(w[1,3:7])>0))
        self.assertTrue(np.all(w[:,6:9]==1.))
        self.assertTrue(np.all(w[:,-2:]==np.float32(.51)))
        field[0,:,:]=0.
        np.testing.assert_allclose(air.weight(field),w*.75,rtol=1.e-6)
        field[0,0,0]=np.nan
        with self.assertRaises(ValueError):
            air.weight(field)

    def test_light(self):
        field=np.zeros((4,360,640),'f4')
        field[:,120:240,160:480]=650.
        original=np.zeros((1080,1920,3),'u1')
        original[:]=(147,84,225)
        for i in (1659,1660,1961,2003):
            self.assertIs(air.apply(original,i),original)
        self.assertIs(air.apply(original,1890,0.),original)
        for value in (-1.,1.1,float('nan')):
            with self.assertRaises(ValueError):
                air.apply(original,1890,value)
        a=air.apply(original,1818,field=field)
        self.assertTrue(np.all(original==[147,84,225]))
        self.assertTrue(np.all(a[:330]==original[:330]))
        self.assertTrue(np.all(a[:,1500:]==original[:,1500:]))
        self.assertLess(int(a[540,960,2]),200)
        self.assertTrue(np.all(a[420:570,600:1200]==a[540,960]))
        np.testing.assert_array_equal(a,air.apply(original,1818,field=field))

    def test_exposure(self):
        with TemporaryDirectory() as folder,patch.object(fold,'CACHE',Path(folder)),\
                patch.object(fold,'measure',lambda plate,i:plate):
            a=Path(folder)/'01818.png'
            base=np.ones((2,2),'f4')
            stamp=a.with_suffix('.light')
            printer=Mock()
            printer.save.side_effect=lambda plate,i:a.write_bytes(b'example')
            with self.assertRaises(ValueError):
                fold.ensure(base,1818,None)
            fold.ensure(base,1818,printer)
            self.assertTrue(stamp.is_file())
            fold.ensure(base,1818,printer)
            with self.assertRaises(ValueError):
                fold.ensure(base*.99,1818,printer)
            a.write_bytes(b'different')
            with self.assertRaises(ValueError):
                fold.ensure(base,1818,printer)
            stamp.unlink()
            with self.assertRaises(ValueError):
                fold.ensure(base,1818,printer)
            self.assertEqual(printer.save.call_count,1)

    @skipUnless(os.environ.get('JOURNEY_CHECK_STAGED')=='1','requires the Strip')
    def test_scene(self):
        s=air.metres(1818)
        self.assertEqual(s.shape,(4,360,640))
        self.assertTrue(np.isfinite(s).all())
        self.assertGreater(np.max(s),1200.)
        self.assertTrue(np.all(s[:,5:40,50:300]==0.))
        d=air.weight(s)
        self.assertGreater(d[115:150,330:380].mean(),.65)
        self.assertLess(d[240:310,125:286].mean(),.01)
        np.testing.assert_array_equal(s,air.metres(1818))
