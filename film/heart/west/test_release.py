"""Small construction tests. These read neither private footage nor voice files."""
from pathlib import Path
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
