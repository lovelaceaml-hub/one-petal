"""Local checks of the schedule and recovery format. No private media required."""
import contextlib
from hashlib import sha256
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

os.environ.setdefault('ONE_PETAL_WORK','.')
from heart.sunrise import density, packs
from . import archive, render, restore
from .performance import BLOCK, CLEARANCE, TEMPO
from heart.people.walking import pulse
from heart.west.ending import FixedLens


def synthetic_motion(root):
    company = root/'company'
    company.mkdir()
    for i in range(3535,3888):
        np.savez(company/('d%d.npz'%i),spp=density(i),index=i)
    target = root/'archive'
    archive.write(target,company,root)
    return company,target


class Journey(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(set(BLOCK),set(range(13)))
        self.assertEqual(set(TEMPO),set(BLOCK))
        self.assertEqual(len(CLEARANCE),13)
        self.assertEqual([i for i,r in BLOCK.items() if r.get('hold',0.)>0.],[3,10])
        t = np.arange(-.5,15.5,1./240.)
        for i,marks in TEMPO.items():
            u = t + sum(d*pulse(t,*s) for d,*s in marks)
            speed = np.diff(u)*240
            self.assertGreater(float(speed.min()),.45)
            self.assertLess(float(speed.max()),1.39)
            if BLOCK[i].get('hold',0.):
                a = BLOCK[i]['cue']
                valid = (t>=a)&(t<=a+BLOCK[i]['hold'])
                np.testing.assert_array_equal(u[valid],t[valid])
        self.assertTrue(all(FixedLens.iris(i/24.)==8.55 for i in range(3528,3888)))

    def test_schedule(self):
        groups = [render.jobs(n) for n in (16,8,6)]
        self.assertEqual(list(map(len,groups)),[162,70,121])
        self.assertEqual(sorted(sum(groups,[])),list(range(3535,3888)))
        self.assertEqual(groups[0][:5],[3633,3587,3609,3654,3687])

    def test_recovery(self):
        with TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            company,target = synthetic_motion(root)
            archive.write(target,company,root)
            self.assertEqual(len(list(target.glob('*.zip'))),6)
            out = root/'restored'
            for title,names,_ in list(packs.content())[2:8]:
                packs.examine(target/(title+'.zip'),names,restore=out)
                for name in names:
                    self.assertEqual((out/name).read_bytes(),
                                     (company/Path(name).name).read_bytes())
            np.savez(company/'d3587.npz',spp=16,index=3588)
            with self.assertRaisesRegex(ValueError,'Source mismatch'):
                archive.write(target,company,root)

    def test_restore_release(self):
        # Exercise the actual recovery entry point with fictitious source
        # contents. A legacy motion frame in members would mask a bad restore.
        with TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            company,target = synthetic_motion(root)
            old = root/'Finishing'
            (old/'Morning set').mkdir(parents=True)
            (old/'Studio inputs.zip').write_bytes(b'studio fixture')
            for index,(title,names,compress) in enumerate(packs.content(),1):
                if 3<=index<=8:
                    continue
                for name in names:
                    (root/name).parent.mkdir(parents=True,exist_ok=True)
                    (root/name).write_bytes(name.encode())
                packs.archive(old/'Morning set'/(title+'.zip'),names,root,compress)
            names = ['daylight/patterns/model%02d'%i for i in range(14)]
            (root/'daylight/patterns').mkdir()
            for name in names:
                (root/name).write_bytes(name.encode())
            ledger = {Path(name).name:('',sha256(name.encode()).hexdigest()) for name in names}
            packs.archive(old/'Walking motion and model sources.zip',names,root,True)
            (old/'Checksums.txt').write_text(''.join(
                sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(root).as_posix()+'\n'
                for p in old.rglob('*.zip')))
            out = root/'recovered'
            with patch.object(restore.reference,'sources',return_value=ledger):
                restore.recover(old,target,out)
                ready = out/'daylight/company'
                self.assertEqual(len(list(ready.glob('d*.npz'))),353)
                self.assertFalse(any((out/'daylight/members').glob('d*.npz')))
                for src in company.glob('*.npz'):
                    self.assertEqual((ready/src.name).read_bytes(),src.read_bytes())
                for n in (6,8,16):
                    src = root/'daylight/members'/('empty-%02d.npy'%n)
                    self.assertEqual((ready/src.name).read_bytes(),src.read_bytes())
                next(target.glob('*.zip')).write_bytes(b'damaged')
                with self.assertRaisesRegex(ValueError,'Archive checksum mismatch'):
                    restore.recover(old,target,None)


if __name__=='__main__':
    unittest.main()
