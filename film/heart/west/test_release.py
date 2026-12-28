"""Small construction tests. These read neither private footage nor voice files."""
from pathlib import Path
import tempfile
from zipfile import ZipFile
import numpy as np
import unittest
from unittest.mock import patch

from heart import edit
from heart.welcome.replace import splice_reels
from heart.west import release, viewing


class West(unittest.TestCase):
    def test_selected_intervals(self):
        changed=[k for a,b in release.REPLACED for k in range(a,b)]
        self.assertEqual(changed, [*range(1464,2004), *range(3528,3888)])
        self.assertEqual(len(changed),900)
        self.assertEqual(edit.CUTS[-1]-len(changed),2988)
        self.assertEqual(release.COUNT,edit.CUTS[-1])
        for i in changed:
            self.assertTrue(any(a<=i<b for a,b in viewing.RANGES))

    def test_display_stays_inside_the_film(self):
        from heart.west.television import FIRST, STOP, coordinates
        self.assertEqual((FIRST, STOP), (2232,2472))
        sizes=[]
        for i in range(FIRST, STOP):
            q=coordinates(i)
            self.assertEqual(q.shape,(54,96,2))
            self.assertTrue(np.isfinite(q).all())
            self.assertGreater(np.diff(q[:,:,0],axis=1).min(),0)
            self.assertGreater(np.diff(q[:,:,1],axis=0).min(),0)
            sizes.append(np.ptp(q[...,0])*96/95)
        self.assertTrue(205<max(sizes)<206)
        self.assertTrue(83<min(sizes)<86)
        self.assertFalse(any(a<STOP and FIRST<b for a,b in release.REPLACED))

    def test_glass_focus(self):
        from heart.west import city
        from heart import route
        near = np.zeros((54, 96, 4), np.uint8)
        near[..., 3] = 255
        near[:, 46:50, 3] = 0
        far = np.full((54,96,3), 183, np.uint8)
        np.testing.assert_array_equal(city.window(1692,near,far), route.glass(1692,near,far))
        new = city.window(1709,near,far)
        old = route.glass(1709,near,far)
        self.assertGreater(int(new[:,48].min()),int(old[:,48].max()))
        self.assertLess(float(new.std()),float(old.std()))
        with self.assertRaises(ValueError):
            city.window(1722,near,far)
        near[...,3] = 255
        np.testing.assert_array_equal(city.window(1722,near,far),far)
        for i in (1463, 2004):
            with self.assertRaises(ValueError):
                city.frame(i)

    def test_twilight_inherits_the_arrival_exposure(self):
        from heart.west import city
        picture = np.full((3, 5, 3), 24000, np.uint16)
        dusk = np.full_like(picture, 11000)
        with patch.object(city.invitation, 'twilight', return_value=dusk) as grade:
            self.assertIs(city.match_twilight(1937, picture), picture)
            grade.assert_not_called()
            levels = [int(city.match_twilight(i, picture)[0, 0, 0]) for i in range(1937, 1976)]
            self.assertTrue(all(b <= a for a, b in zip(levels, levels[1:])))
            self.assertEqual(levels[-2:], [11000, 11000])
            self.assertLess(max(abs(np.diff(levels))), 530)
            self.assertIs(city.match_twilight(2003, picture), dusk)
            self.assertEqual(grade.call_args.args[1], 2003)
            self.assertEqual(grade.call_args.args[2], city.route.WD/'flight/tissue')

    def test_aerial_package(self):
        from heart.west import inputs
        with tempfile.TemporaryDirectory() as tmp:
            wd=Path(tmp)
            for root, names in [(wd, inputs.LAYER), (wd/'stage',inputs.STAGED),
                                (wd/'boulevard/west',inputs.RENDER)]:
                for name in names:
                    path=root/name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(name.encode())
            arc=wd/'data.zip'
            inputs.build('aerial',wd,wd/'stage',arc,'4'*40)
            with self.assertRaises(FileExistsError):
                inputs.build('aerial',wd,wd/'stage',arc,'4'*40)
            (wd/inputs.LAYER[0]).write_bytes(b'changed')
            with self.assertRaises(ValueError):
                inputs.verify(arc,work=wd)
            with ZipFile(arc,'a') as z:
                z.writestr('unlisted.txt',b'extra')
            with self.assertRaises(ValueError):
                inputs.verify(arc)

    def test_close_groups(self):
        with patch('heart.welcome.replace.av.open', side_effect=RuntimeError('reached reader')):
            for a,b,marks in [(1464,1536,()), (1464,1536,(1464.0,)),
                              (1464,1536,(0,1464)), (1464,1536,(1464,3888)),
                              (1464,1692,(1464,)), (1464,1536,(1464,1512))]:
                with self.assertRaises(ValueError):
                    splice_reels(None,[(a,b,None)],Path('unused.mov'),extra_cuts=marks)
            with self.assertRaisesRegex(RuntimeError, 'reached reader'):
                splice_reels(None,[(1464,1536,None)],Path('unused.mov'),extra_cuts=(1464,))

    def test_phrase_not_split(self):
        earlier={1:(0,630),2:(630,1278),5:(2137,2520),6:(2520,3402)}
        full=earlier|viewing.CHAPTERS
        self.assertEqual([f for n in range(1,8) for f in range(*full[n])],
                         list(range(release.COUNT)))
        self.assertGreater(full[3][1],1725)
        self.assertLess(full[4][0],1792)
        self.assertEqual(full[3][1],full[4][0])


if __name__ == '__main__':
    unittest.main()
