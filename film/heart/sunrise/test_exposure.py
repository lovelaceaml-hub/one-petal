"""Run with the image environment. No private input or network required."""
from collections import Counter
from fractions import Fraction
import os
import unittest
import numpy as np

os.environ.setdefault('ONE_PETAL_WORK','.')
from heart.sunrise import density
from heart.sunrise.lens import camera,focus,stop,FIRST,END,lettering,W,H
from heart.sunrise.reference import sources
from heart.last import type_over
from heart import edit


class Camera(unittest.TestCase):
    def test_reel(self):
        self.assertEqual(edit.CUTS[-2:],(FIRST,END))
        self.assertEqual(Fraction(END-FIRST,24),15)
        self.assertEqual(Fraction(FIRST,24),147)
        self.assertEqual(Counter(map(density,range(3535,END))),{6:121,8:70,16:162})

    def test_gate(self):
        samples = np.arange(FIRST,END)/24.
        left,top,zoom = np.array(list(map(camera,samples))).T
        self.assertTrue(np.all(left>.084) and np.all(top>0.))
        self.assertTrue(np.all(np.maximum(left,top)+1./zoom<1.))
        # Track the centre and four corners in output pixels per frame.
        for start,n in ((left,W),(top,H)):
            for u in (0.,.5,1.):
                q = (start+u/zoom)*n
                self.assertLess(abs(np.diff(q)).max(),2.4)
                self.assertLess(abs(np.diff(q,n=2)).max(),.13)

    def test_iris(self):
        levels = np.array([focus(i/24.) for i in range(FIRST,END)])
        peak = np.min(levels)
        self.assertTrue(3.<peak<3.5)
        self.assertGreater(focus(161.),2.6*peak)
        self.assertTrue(np.all(levels[84:156]==peak))
        self.assertLess(abs(np.diff(levels)).max(),.40)
        z = np.full((112,144),36.,'f4')
        white = np.ones(z.shape+(3,),'f4')
        mask = np.zeros_like(z)
        mask[36:78,42:107] = 1.
        np.testing.assert_allclose(stop(white,z,peak,mask),white,atol=.00002)
        dot = np.zeros_like(white)
        dot[54,71] = 1.
        images = [stop(dot,d,peak,m) for d,m in ((z,None),(z,mask),(z*.41,None))]
        self.assertGreater(images[0].max(),images[1].max())
        self.assertGreater(images[1].max(),images[2].max())
        self.assertLess(abs(images[0].sum()-3.),.001)

    def test_card(self):
        pixels = np.full((H,W,3),31007,'u2')
        for sec in (148.,155.5,156.2,158.9,160.3,161.96):
            i = round(sec*24)
            np.testing.assert_array_equal(lettering(pixels.copy(),i),type_over(pixels.copy(),i))
        frame = lettering(pixels.copy(),3670)
        lit = np.max(frame.astype(int)-31007,axis=2)>10000
        y,x = np.nonzero(lit)
        self.assertGreater(len(x),2000)
        self.assertTrue(y.min()>=867 and y.max()<1000 and x.max()<1005)

    def test_patterns(self):
        records = sources()
        self.assertEqual(len(records),14)
        self.assertIn('base.obj',records)
        self.assertIn('Neutral_FW.bvh',records)
        for name,(address,digest) in records.items():
            self.assertRegex(digest,'^[0-9a-f]{64}$')
            if name!='Neutral_FW.bvh':
                self.assertTrue(address.startswith('https://'))


if __name__=='__main__':
    unittest.main()
