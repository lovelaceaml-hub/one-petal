"""Check the Journey clock, optics, release gates and lettering.

Run with the picture Python. Set JOURNEY_CHECK_STAGED=1 only in the isolated
stage with the West inputs, regenerated early holdouts and Liberty exports.
"""
from pathlib import Path
import hashlib
import json
import os
import tempfile
import unittest
import numpy as np

os.environ.setdefault('ONE_PETAL_WORK','.')
from heart.air import wind
from heart.journey import fold, heartlight, optics, pollen, release
from heart import route


class Edit(unittest.TestCase):
    def test_order(self):
        intervals=release.REELS
        position=[i for a,b in intervals for i in range(a,b)]
        self.assertEqual(position,sorted(set(position)))
        self.assertEqual((len(intervals),len(position)),(13,1692))
        self.assertTrue(all(0<=a<b<=3888 for a,b in intervals))
        old=release.replace.edit.CUTS
        self.assertFalse(any(a<i<b for a,b in intervals for i in old))
        self.assertEqual(len(set(range(3888))-set(position)),2196)
        self.assertFalse(set(range(2004,3203))&set(position))
        self.assertTrue(set(range(heartlight.START,heartlight.END))<=set(position))
        for a,b,*_ in pollen.WIND:
            self.assertTrue(set(range(a-1,b+17))<=set(position))

    def test_bad_cuts(self):
        for intervals in [(), ((5,7),(5,7)), ((2,6),(3,7)), ((6,8),(1,4)),
                          ((0,669),), ((14,14),), ((-1,50),), ((3500,3889),)]:
            with self.assertRaises(ValueError):
                release.boundaries(None,intervals)

    def test_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            work=Path(temp)
            movie=work/'0298.mp4'
            movie.write_bytes(b'test')
            record=movie.with_suffix('.checks.json')
            rows=[dict(frame=i,bgr48le_sha256=hashlib.sha256(str(i).encode()).hexdigest())
                  for i in range(298,346)]
            saved=dict(first=298,stop=346,pictures=rows,sha256=release.sha(movie),packets=48)
            record.write_text(json.dumps(saved))
            def load():
                return list(release.sources(work,release.DUST[:1]))
            self.assertEqual(load(),[(298,346,movie)])
            for bad in [dict(pictures=rows[:-1]),dict(sha256='0'*64),dict(packets=49),
                        dict(pictures=[dict(r,bgr48le_sha256='f'*64) for r in rows])]:
                record.write_text(json.dumps({**saved,**bad}))
                self.assertRaises(ValueError,load)
            record.write_text(json.dumps(saved))
            movie.write_bytes(b'changed')
            self.assertRaises(ValueError,load)


class Lens(unittest.TestCase):
    def test_scale_and_continuity(self):
        phase=np.arange(1296,2004,.5)/24.
        new=np.array([fold.path(t) for t in phase])
        old=np.array([wind.path(t) for t in phase])
        self.assertTrue(np.isfinite(new).all())
        np.testing.assert_allclose(new[:,:2],old[:,:2],atol=1.e-9)
        np.testing.assert_allclose(new[:,4:],old[:,4:],atol=1.e-9)
        np.testing.assert_allclose(new[:,3]/new[:,2],old[:,3]/old[:,2],atol=1.e-9)
        self.assertLess(np.max(np.abs(np.diff(np.log(new[:,3])))),.026)
        ends=(phase<=1490./24.)|(phase>=1997./24.)
        np.testing.assert_allclose(new[ends],old[ends],atol=1.e-8)

    def test_field(self):
        base=np.zeros((1080,1920,3),'u1')
        base[:540,:960,2]=190
        base[:540,960:,0]=190
        for i in (1296,1462,1558,1643,1692,1818,1925,1997,2003):
            m=fold.measure(base,i)
            self.assertTrue(np.isfinite(m).all())
            self.assertEqual(m.shape,(55,))
            lamps=m[27:51].reshape(4,6)
            self.assertTrue((lamps[:,3:]>=0.).all())
            self.assertLess(lamps[0,5],lamps[1,5])
            self.assertLess(lamps[1,3],lamps[0,3])
            if i in (1296,1997,2003):
                self.assertEqual(m[-1],0.)
                self.assertIs(optics.weather(base,i),base)
            else:
                self.assertAlmostEqual(m[-1],1.)
                self.assertEqual(optics.weather(base,i).dtype,'u1')

    def test_aperture(self):
        near=np.zeros((90,160,4),'u1')
        far=np.full((90,160,3),122,'u1')
        self.assertEqual(route.glass(1660,near,far).max(),0)
        with self.assertRaises(ValueError):
            route.glass(1722,near,far)
        near[:,:,3]=255
        np.testing.assert_array_equal(route.glass(1722,near,far),far)
        for a,b,strength in [optics.FOCUS,optics.THROUGH]:
            r=[strength*route.smooth(i,a,b) for i in range(1660,1724)]
            self.assertTrue(np.all(np.diff(r)>=0.))
            self.assertEqual((r[0],r[-1]),(0.,strength))

    def test_occlusion(self):
        mask=np.uint8([[0,127,255],[255,255,0]])
        z=pollen.visible(50,40,5,4,(51,41,mask))
        np.testing.assert_allclose(z[1:3,1:4],1.-mask/255.)
        np.testing.assert_array_equal(z[:,[0,4]],1.)
        self.assertEqual(pollen.visible(53,42,1,1,(51,41,mask))[0,0],1.)
        self.assertEqual(pollen.visible(51,42,1,1,(51,41,mask))[0,0],0.)
        self.assertEqual(len(pollen.SHUTTER),7)
        self.assertAlmostEqual(float(pollen.SHAPE.sum()),1.)
        self.assertAlmostEqual(float(pollen.SHUTTER@pollen.SHAPE),0.)
        np.testing.assert_allclose(pollen.project(np.array([[0,0,-1],[1,1,-10]]),500),
                                   [[960,540],[1010,490]])

    def test_type(self):
        block,alpha,_,width,pad=heartlight.title()
        self.assertEqual((block[1].start+pad+width*.5,heartlight.BASELINE),(959.5,542))
        self.assertEqual((heartlight.SIZE,heartlight.TRACKING),(79,.005))
        img=np.full((1080,1920,3),13000,'u2')
        for i in (3220,3221,3312,3313):
            np.testing.assert_array_equal(heartlight.paint(img.copy(),i),img)
        early=heartlight.paint(img.copy(),3229)
        stable=heartlight.paint(img.copy(),3255)
        left=np.arange(alpha.shape[1])[None,:]<alpha.shape[1]*.5
        fill=alpha>.98
        value=early[block][:,:,2].astype(float)
        self.assertGreater(value[left&fill].mean(),value[~left&fill].mean())
        self.assertGreater(stable[block][:,:,2][fill].min(),63000)
        np.testing.assert_array_equal(stable[:160],img[:160])
        np.testing.assert_array_equal(stable[840:],img[840:])
        np.testing.assert_array_equal(stable,heartlight.paint(img.copy(),3292))


@unittest.skipUnless(os.environ.get('JOURNEY_CHECK_STAGED')=='1','requires private stage')
class Production(unittest.TestCase):
    def test_birth_and_release(self):
        grains=pollen.grains()
        self.assertEqual(len(grains),109)
        for g in grains:
            self.assertTrue(9.4<=g.lifetime<=16.5)
            a=np.where(pollen.rim()[0]==g.vertex)[0]
            self.assertEqual(len(a),1)
            pt=pollen.candidates(g.birth)[0][a[0]]
            np.testing.assert_allclose(pt,g.cloud(0.),atol=1.e-9)
            np.testing.assert_allclose(g.glint(np.array([-1,g.lifetime+1])),0.,atol=1.e-10)
        self.assertEqual(max(len(pollen.active(i)) for i in range(3888)),9)
        self.assertFalse(any(pollen.active(i) for i in range(1630,1788)))
        self.assertFalse(any(pollen.active(i) for i in range(1944,3888)))
        for i in (319,705,857,1034,1215):
            raw=np.full((1080,1920,3),22000,'u2')
            new=pollen.expose(raw.copy(),i)
            self.assertTrue(np.all(new>=raw))
            self.assertGreater(new.max(),raw.max())
            # The veil extends beyond the spark. Count visible changes of at least
            # one 8-bit code on this neutral test background, not 16-bit rounding.
            self.assertLess(np.sum(new[:,:,2]-raw[:,:,2]>=257),raw.shape[0]*raw.shape[1]*.004)
            np.testing.assert_array_equal(new,pollen.expose(raw.copy(),i))

    def test_projection(self):
        for i in range(1430,1490):
            x,y=optics.project(i/24.,optics.gold())*[1920,1080]
            self.assertTrue(9<x<1911 and 9<y<1071)
        img=np.full((1080,1920,3),31351,'u2')
        np.testing.assert_array_equal(optics.torch(img.copy(),1462),img)
        img.fill(49400)
        lit=optics.torch(img.copy(),1462)
        self.assertGreater(lit[:,:,2].max(),img.max())
        self.assertGreater(lit[:,:,2].max(),lit[:,:,0].max())
        self.assertTrue((lit>=img).all())


if __name__=='__main__':
    unittest.main()
