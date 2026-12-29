"""Synthetic footage-free regression tests for the moving letter surface."""
import unittest
import cv2
import numpy as np
from . import scatter

cv2.setNumThreads(1)


def stamp():
    a = np.zeros((400,880),np.uint8)
    cv2.putText(a,'STAR',(190,278),cv2.FONT_HERSHEY_SIMPLEX,6.2,
                238,25,cv2.LINE_AA)
    w = np.empty((*a.shape,4),dtype=np.float32)
    w[:,:,3] = a.astype(np.float32)/255.
    w[:,:,:3] = w[:,:,3,None]*np.array([127.,209.,249.],np.float32)
    return w


class TestScatter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.word=stamp()
        cls.plane=(140.,80.,718.,337.)

    def test_ends_and_blank(self):
        q=self.word.copy()
        blank=np.zeros_like(q)
        for k in ('sand','star','wind'):
            a=scatter(0,q,0.,k)
            b=scatter(1,q,1.,k)
            self.assertTrue(np.array_equal(q,a))
            self.assertFalse(np.shares_memory(a,q))
            self.assertFalse(b.any())
            self.assertFalse(scatter(0,blank,.5,k).any())
            self.assertFalse(scatter(0,blank,.5,k,self.plane).any())
        np.testing.assert_array_equal(q,self.word)

    def test_timing_replays_when_scrubbed(self):
        for k in ('sand','star','wind'):
            a=scatter(645,self.word,.45,k,self.plane)
            scatter(670,self.word,.95,k,self.plane)
            b=scatter(645,self.word,.45,k,self.plane)
            np.testing.assert_array_equal(a,b)
            # Changing the frame id must never reseed noise.
            np.testing.assert_array_equal(a,scatter(991,self.word,.45,k,self.plane))
            z=scatter(645,self.word,.45,k,self.plane,span=16)
            self.assertGreater(np.abs((z-a)[:,:,3]).sum(),10.)

    def test_premultiplication(self):
        for k in ('sand','star','wind'):
            for p in (.04,.25,.61,.78,.88,.993):
                layer=scatter(673,self.word,p,k)
                alpha=layer[:,:,3]
                self.assertTrue(np.isfinite(layer).all())
                self.assertGreaterEqual(float(layer.min()),0.)
                self.assertLessEqual(float(alpha.max()),1.)
                self.assertLess(float((layer[:,:,:3]-255.*alpha[:,:,None]).max()),.002)
                self.assertFalse(layer[:,:,:3][alpha==0.].any())
                self.assertEqual(self.word.dtype,layer.dtype)

    def test_material_transport(self):
        q=self.word
        y,x=np.indices(q.shape[:2])
        dist=np.hypot(x-q.shape[1]*.5,y-q.shape[0]*.5)
        source_radius=np.average(dist,weights=q[:,:,3])
        source_x=np.average(x,weights=q[:,:,3])
        source_y=np.average(y,weights=q[:,:,3])
        for k in ('sand','star','wind'):
            a=scatter(0,q,.50,k,self.plane)[:,:,3]
            self.assertGreater(float(a[q[:,:,3]==0.].sum()),100.)
            b=scatter(0,q,.80,k,self.plane)[:,:,3]
            if k=='star':
                self.assertLess(np.average(dist,weights=b),source_radius*.65)
            elif k=='sand':
                self.assertGreater(np.average(x,weights=a),source_x+25.)
            else:
                self.assertLess(np.average(y,weights=a),source_y-24.)
                self.assertLess(np.average(x,weights=b),source_x-40.)
            c=scatter(0,q,.975,k,self.plane)[:,:,3]
            self.assertLess(float(c.sum()),float(q[:,:,3].sum())*.001)

    def test_temporal_alignment(self):
        # A six-pixel motion on the screen must retain the field on the
        # letter face. Compare the common interior after undoing the motion.
        moved=np.roll(self.word,6,axis=1)
        plane=tuple(a+b for a,b in zip(self.plane,(6,0,6,0)))
        for k in ('sand','wind'):
            a=scatter(0,self.word,.50,k,self.plane)
            b=scatter(1,moved,.50,k,plane)
            np.testing.assert_allclose(a[:,20:-20,3],b[:,26:-14,3],atol=.0001)
        a=scatter(0,self.word,.5,'star',self.plane)
        b=scatter(1,self.word,.500001,'star',self.plane)
        self.assertLess(float(np.abs(a[:,:,3]-b[:,:,3]).mean()),.0001)

    def test_bad_clock_and_cutoffs(self):
        with self.assertRaises(TypeError):
            scatter(0.5,self.word,.1,'sand')
        for p in (float('inf'),float('nan')):
            with self.assertRaises(ValueError):
                scatter(0,self.word,p,'sand')
        for box in ((0,0,0,12),(2,4,-5,64),(1,1,1,float('nan'))):
            with self.assertRaises(ValueError):
                scatter(0,self.word,.5,'wind',box)
        with self.assertRaises(ValueError):
            scatter(0,self.word,.1,'sand',span=0)
        with self.assertRaises(ValueError):
            scatter(0,self.word.astype(np.uint8),.5,'star')
        self.assertFalse(scatter(0,self.word,.3,'star',(999,0,1500,1080)).any())
        self.assertTrue(scatter(0,self.word,.3,'sand',(-128,-50,682,480)).any())


if __name__=='__main__':
    unittest.main()
