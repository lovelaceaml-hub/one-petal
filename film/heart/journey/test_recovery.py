"""Exercise recovery boundaries with a tiny made-up scene and archive."""
from hashlib import sha256
import io
import os
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest
import zstandard

os.environ.setdefault('ONE_PETAL_WORK','.')
from heart.journey import stage, playback, release


def make_part(root):
    f = root/'fixture.tar.zst'
    contents = b'checked geometry'
    m = 'film/set/mesh.bin'
    n = 'film/set/current.bin'
    with io.BytesIO() as dst:
        with tarfile.open(fileobj=dst, mode='w') as t:
            solid=tarfile.TarInfo(m)
            solid.size=len(contents)
            t.addfile(solid,io.BytesIO(contents))
            ref=tarfile.TarInfo(n)
            ref.type=tarfile.SYMTYPE
            ref.linkname='mesh.bin'
            t.addfile(ref)
        f.write_bytes(zstandard.ZstdCompressor().compress(dst.getvalue()))
    meta={'size':f.stat().st_size,'sha256':stage.digest(f)}
    entries={m:{'size':len(contents),'sha256':sha256(contents).hexdigest()},n:{'link':'mesh.bin'}}
    return f,meta,entries


class Staging(unittest.TestCase):
    def test_packs(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            stage_dir=root/'stage'
            stage_dir.mkdir()
            f,meta,entries=make_part(root)
            self.assertEqual(stage.inspect(stage_dir,entries,True),entries)
            stage.install(stage_dir,f,meta,entries)
            self.assertFalse(stage.inspect(stage_dir,entries))
            self.assertEqual((stage_dir/'film/set/current.bin').read_bytes(),b'checked geometry')
            (stage_dir/'film/set/mesh.bin').write_bytes(b'new size')
            with self.assertRaises(ValueError):
                stage.inspect(stage_dir,entries,allow_missing=True)

    def test_reject_wrong_checks(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            stage_dir=root/'stage'
            stage_dir.mkdir()
            f,meta,entries=make_part(root)
            with self.assertRaises(ValueError):
                stage.install(stage_dir,f,dict(meta,sha256='a'*64),entries)
            entries['film/set/mesh.bin']['sha256']='0'*64
            with self.assertRaises(ValueError):
                stage.install(stage_dir,f,meta,entries)
            self.assertFalse(list(stage_dir.iterdir()))

    def test_no_escape(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            stage_dir=root/'stage'
            stage_dir.mkdir()
            (stage_dir/'film').symlink_to(root,target_is_directory=True)
            with self.assertRaises(ValueError):
                stage.secure(stage_dir,'film/set/mesh.bin')


class Screening(unittest.TestCase):
    def test_clock(self):
        self.assertEqual([i for a,b,_ in playback.CHAPTERS.values() for i in range(a,b)],list(range(3888)))
        for key,(a,b,_) in playback.OPTIONS.items():
            x,y,ranges=playback.inputs_for(a,b)
            self.assertTrue(0<=x<=a<b<=y<=3888,key)
            self.assertTrue(b-a>=96)
            self.assertTrue(all(x<=l<r<=y for l,r in ranges),key)
            changed={i for l,r in release.REELS for i in range(l,r)}
            self.assertEqual(changed.intersection(range(x,y)),{i for l,r in ranges for i in range(l,r)})
        self.assertEqual(playback.inputs_for(2137,2520)[2],())
        self.assertEqual(playback.inputs_for(3528,3888)[2],(release.ARRIVAL,))

    def test_studies(self):
        self.assertEqual(playback.inputs_for(630,923),(346,948,((666,762),(816,912))))
        self.assertEqual(playback.inputs_for(1278,1764)[2][-1],(1692,1908))
        paths={playback.location(Path('studies'),key) for key in playback.OPTIONS}
        self.assertEqual(len(paths),len(playback.OPTIONS))


if __name__=='__main__':
    unittest.main()
