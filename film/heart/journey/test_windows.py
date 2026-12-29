"""Verify the projected lighting check with analytic angles and luma changes."""
import unittest
import numpy as np

from heart.journey import windows


class LocalLight(unittest.TestCase):
    def test_preserve_pixel_centres(self):
        pose=np.array([0.,0.,0.,1.,0.,0.,0.,1.,0.,0.,0.,1.,1.])
        plane=((10,15,19,22),(0.,0.,1.),12.)
        world=windows.facade(pose,plane)
        self.assertEqual(world.shape,(7,9,3))
        np.testing.assert_allclose(world[:,:,2],12.)
        x,y=windows.project(pose,world)
        j,i=np.mgrid[15:22,10:19]
        np.testing.assert_allclose(x,i)
        np.testing.assert_allclose(y,j)
        pose[0]=.025
        np.testing.assert_allclose(windows.project(pose,world)[0],i-2.)

    def test_reversal(self):
        samples=np.array([[10.,10.,28.],[11.,24.,14.],[15.,13.,26.]])
        np.testing.assert_allclose(windows.reverse(*samples),[0,11,12])
        np.testing.assert_allclose(windows.reverse(*samples[::-1]),[0,11,12])

    def test_catch_a_single_bright_picture_in_a_moving_window(self):
        pose=np.array([0.,0.,0.,1.,0.,0.,0.,1.,0.,0.,0.,1.,1.])
        track=np.stack([pose]*344)
        track[:,0]=np.arange(344)*.0009
        dark=np.full((1080,1920),19.,'f4')
        bright=dark+30
        frames=((i,bright if i==1860 else dark) for i in range(*windows.WINDOWS))
        result=windows.patches(frames,track)
        for q in result.values():
            self.assertEqual(q['typical'],0)
            self.assertEqual(q['peak']['frame'],1860)
            self.assertAlmostEqual(q['boundary']['p90'],30,3)
