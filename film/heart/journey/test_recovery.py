"""Exercise recovery boundaries with a tiny made-up scene and archive."""
from hashlib import sha256
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import shutil
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zstandard

os.environ.setdefault('ONE_PETAL_WORK','.')
from heart.journey import stage, playback, release


class ArchiveTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('zip'), 'Requires the zip command')
    def test_private_restore_labels_and_payload(self):
        from recut import archive
        with TemporaryDirectory() as base:
            root = Path(base)
            movie = root/'example.bin'
            movie.write_bytes(bytes(range(256))*4600)
            expected = sha256(movie.read_bytes()).hexdigest()
            for name,screening,kind in [('master',False,'HEVC'),('screening',True,'H.264')]:
                with self.subTest(name=name), redirect_stdout(io.StringIO()):
                    out = root/name
                    archive.pack(movie,out,1,'Example',screening=screening)
                    guide = (out/f'Restore the {name}.txt').read_text()
                    self.assertIn(kind,guide)
                    self.assertIn(expected,guide)
                    self.assertEqual(archive.verify([out/'Example.z01',out/'Example.zip'],movie),expected)
                    with (out/'Example.z01').open('r+b') as fp:
                        fp.seek(900)
                        fp.write(b'changed')
                    with self.assertRaisesRegex(ValueError,'restored file changed'):
                        archive.verify([out/'Example.z01',out/'Example.zip'],movie)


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
    def test_silhouette(self):
        from heart.journey.silhouette import measure, pick
        import numpy as np
        matte=np.zeros((72,120),dtype=np.uint8)
        pic=np.full((*matte.shape,3),85,dtype=np.uint8)
        with self.assertRaises(ValueError):
            measure(pic,matte)
        matte[16:45,26:94]=255
        quiet=measure(pic,matte)
        self.assertEqual(quiet['delta_e'],0.)
        pic[matte>0]=[165,157,218]
        vivid=measure(pic,matte)
        self.assertGreater(vivid['delta_e'],20.)
        self.assertEqual(quiet['area_px'],vivid['area_px'])
        rows=[dict(frame=t,delta_e=q) for t,q in enumerate([.3,.8,None,.2]+[1.]*11+[.6])]
        self.assertEqual(pick(rows,'delta_e'),[(3,.2),(15,.6)])

    def test_receipt(self):
        """A progress line must not spoil the guide's JSON input."""
        output,log=io.StringIO(),io.StringIO()
        fmt=[{'codec_name':'pcm_s24le','duration_ts':7776000}]
        def cut(_,parts,dest,**k):
            dest.write_bytes(b'checked')
        with TemporaryDirectory() as tmp, redirect_stdout(output), redirect_stderr(log), \
                patch.object(release,'boundaries',return_value=[]), \
                patch.object(release,'sources',return_value=[]), \
                patch.object(release.deliver,'info',return_value=fmt), \
                patch.object(release.deliver,'audio_hash',return_value=b'PCM'), \
                patch.object(release.replace,'splice_reels',side_effect=cut), \
                patch.object(release.replace,'verify',side_effect=lambda *_:print('progress')):
            root=Path(tmp)
            inp=root/'input'
            inp.write_bytes(b'original')
            release.assemble(root,inp,inp,root/'out',test=True)
            self.assertFalse((root/'out').exists())
        note=json.loads(output.getvalue())
        self.assertIn('progress',log.getvalue())
        self.assertEqual((note['mode'],note['replaced']),('splice test',48))

    def test_artwork(self):
        from heart.journey import artwork
        import numpy as np
        clocks=[i for rows in artwork.PICKS.values() for i in rows.values() if i is not None]
        self.assertEqual(len(set(clocks)),14)
        self.assertTrue(all(sum(a<=i<b for a,b in release.REELS)==1 for i in clocks))
        pic=np.full((1080,1920,3),32768,dtype=np.uint16)
        with TemporaryDirectory() as tmp,redirect_stdout(io.StringIO()):
            root=Path(tmp)
            artwork.save(root,'Sample',pic)
            before=artwork.sha(root/'Sample.png')
            artwork.save(root,'Sample',pic)
            pic[1000,100,1]+=1
            with self.assertRaises(ValueError):
                artwork.save(root,'Sample',pic)
            self.assertEqual(artwork.sha(root/'Sample.png'),before)
            with self.assertRaises(ValueError):
                artwork.save(root,'Short',pic[:,1:])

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
        from heart.journey import artwork, evidence
        self.assertEqual(tuple(release.REELS),evidence.REELS)
        self.assertEqual(playback.CHAPTERS,evidence.CHAPTERS)
        self.assertEqual(playback.STUDIES,evidence.STUDIES)
        self.assertEqual(tuple(title for group in artwork.PICKS.values() for title in group),
                         evidence.STILLS)
        self.assertEqual(playback.inputs_for(630,923),(346,948,((666,762),(816,912))))
        self.assertEqual(playback.inputs_for(1278,1764)[2][-1],(1692,1908))
        paths={playback.location(Path('studies'),key) for key in playback.OPTIONS}
        self.assertEqual(len(paths),len(playback.OPTIONS))


if __name__=='__main__':
    unittest.main()
