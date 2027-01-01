"""Synthetic tests for the private review archive validator."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from heart.journey import evidence


def put(root, rel, data):
    path=root/rel
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)
    return path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_file(root,rel,value):
    return put(root,rel,(json.dumps(value)+'\n').encode())


class EvidenceTest(unittest.TestCase):
    def fixture(self,base):
        work=base/'work'; delivery=base/'delivery'
        original_indexes=evidence.STAGE_INDEXES.copy()
        self.addCleanup(lambda: setattr(evidence,'STAGE_INDEXES',original_indexes))
        for rel,data in (('records/Journey.txt',b'journey notes'),
                         ('records/source-recovery.md',b'recovery guide')):
            put(work,rel,data)
        for i in range(3):
            name=sorted(evidence.STAGE_INDEXES)[i]
            json_file(work,'records/Stage/'+name,{'parts':[]})
        evidence.STAGE_INDEXES={p.name:digest(p) for p in (work/'records/Stage').glob('*.json')}
        for name,first,stop in (('Harbor',1296,1724),('Lake',1660,2004),('Arrivals',3535,3888)):
            rows=''.join(f'{i},24,{i:064x}\n' for i in range(first,stop))
            put(work,f'records/Review/{name}.csv',('frame,rate,sha256\n'+rows).encode())
        for name in ('West','Journey'):
            json_file(work,f'records/Review/{name}.json',
                      {'first':0,'stop':3888,'fps':24,'pictures':3888,
                       'source':'c'*64 if name=='West' else hashlib.sha256(b'joined master').hexdigest(),
                       'frames':[{'frame':i} for i in range(3888)]})

        reel_hashes={}
        for start,stop in evidence.REELS:
            name='ending.mp4' if start==3528 else f'{start:04d}.mp4'
            movie=put(work,'output/'+name,b'reel-'+str(start).encode())
            reel_hashes[str(start)]=digest(movie)
            rows=[{'frame':i,'bgr48le_sha256':hashlib.sha256(str(i).encode()).hexdigest()}
                  for i in range(start,stop)]
            note={'pictures':rows,'sha256':digest(movie)}
            if start==3528:
                note.update(width=1920,height=1080,fps=24,aperture_px=8.55,foreground_samples=48)
                for row in rows: row['foreground_sha256']='b'*64
            else:
                note.update(first=start,stop=stop,packets=stop-start,sha256=digest(movie))
            receipt='ending.checks.json' if start==3528 else f'{start:04d}.checks.json'
            json_file(work,'output/'+receipt,note)

        final=put(delivery,evidence.MASTER_NAME,b'joined master')
        mix=put(delivery,'Sound/'+evidence.MIX_NAME,b'final wav')
        captions=put(delivery,'Sound/One Petal - Journey.srt',b'approved cues')
        full=put(delivery,evidence.PLAYBACK_NAME,b'full playback')
        compact=put(delivery,evidence.COMPACT_NAME,b'compact playback')
        for label,src in (('Master',final),('Compact',compact)):
            json_file(work,f'records/Review/Windows {label}.json',
                      {'source':digest(src),'camera':'1'*64,
                       'rails':[{'frame':f,'maximum_loss':0} for f in range(1686,1725)],
                       'windows':{k:{'rows':[{'frame':f} for f in range(1848,1873)]}
                                  for k in ('near','far')}})
        for name in evidence.STILLS:
            put(delivery,'Stills/'+name+'.png',b'png '+name.encode())
        still_rows=[]
        frames=(None,None,None,705,857,1034,1252,1462,1558,1643,1692,1818,1912,3258,3633,3731,3887)
        for name,frame in zip(evidence.STILLS,frames):
            p=delivery/'Stills'/(name+'.png')
            row={'file':p.name,'sha256':digest(p),'frame':frame}
            if frame is not None: row['bgr48le_sha256']=hashlib.sha256(str(frame).encode()).hexdigest()
            still_rows.append(row)
        json_file(work,'records/Review/Stills.json',still_rows)
        for start in evidence.SILHOUETTES:
            stop=dict(evidence.REELS)[start]
            json_file(work,f'records/Review/Silhouette {start}.json',
                      {'first':start,'stop':stop,'sha256':reel_hashes[str(start)],
                       'pictures':[{'frame':i} for i in range(start,stop)]})
        for name in ('Spiral West','Spiral Journey'):
            note={'master':'c'*64,'measured':{'first':2895,'stop':3037,'pictures':142}}
            if name=='Spiral Journey': note['master']=digest(final)
            json_file(work,'records/Review/'+name+'.json',note)

        json_file(work,'log/assemble',{'mode':'release','master':digest(final),'mix':digest(mix),
            'source':'c'*64,'frames':3888,'ranges':[list(x) for x in evidence.REELS],
            'retained':2196,'replaced':1692,'reels':reel_hashes,'pcm':'SHA256='+'d'*64,
            'checked':'All packet hashes, joins, decoded picture and 24-bit sound'})
        for label,groups,folder in (('check-chapters',evidence.CHAPTERS,'Chapters'),
                                    ('check-studies',evidence.STUDIES,'Studio/Studies/Motion')):
            lines=[]
            for key,(first,stop,title) in groups.items():
                rel=f'{folder}/{key} - {title}.mp4' if label=='check-chapters' else f'{folder}/{title}.mp4'
                movie=put(delivery,rel,b'clip '+key.encode())
                lines.append({'key':key,'first':first,'stop':stop,'basis':'joined master','source':digest(final),
                              'sha256':digest(movie),'bytes':movie.stat().st_size,
                              'pictures':stop-first,'min_ssim':.99,
                              'offset':0,'windows':4,'correlation':.999})
            put(work,'log/'+label,('\n'.join(json.dumps(x) for x in lines)+'\n').encode())
        put(delivery,'Studio/Studies/Motion/Two greetings.mp4',b'silent auxiliary')
        for rel,movie,is_compact in (('log/screen-full',full,False),('log/screen-small',compact,True)):
            note={'source':digest(final),'sha256':digest(movie),'bytes':movie.stat().st_size,
                  'compact':is_compact,'captions':19,'captions_default':False,'srt_sha256':digest(captions),
                  'audio':{'samples':7776000,'checks':5,'max_sample_offset':0,'minimum_correlation':.999,
                           'lufs':-16.,'dBTP':-1.3},'video':{'pictures':3888,'min_ssim':.95}}
            prefix='Compact analysis passed\n' if is_compact else ''
            put(work,rel,(prefix+json.dumps(note,indent=2)+'\n').encode())
        json_file(work,'records/Review/Television.json',[
            dict(path=path,start=start,movie=digest(delivery/path),inset='3'*64,
                 first=2232,stop=2472,count=240,picture_rate=24,lowest_match_frame=2238,
                 min_luma_match=.94,median_luma_match=.99,median_five_seconds_off=.08)
            for path,start in evidence.PANELS])
        return work,delivery

    def test_panel_must_track_the_same_inset_in_every_movie(self):
        with tempfile.TemporaryDirectory() as tmp:
            work,delivery=self.fixture(Path(tmp))
            rel='records/Review/Television.json'
            for key,value in (('inset','4'*64),('movie','0'*64),('start',0),('stop',2471),
                              ('median_five_seconds_off',.998),('min_luma_match',.3)):
                with self.subTest(field=key):
                    rows=json.loads((work/rel).read_text())
                    original=rows[-1][key]
                    rows[-1][key]=value
                    json_file(work,rel,rows)
                    with self.assertRaisesRegex(ValueError,'[Tt]elevision'):
                        evidence.validate(work,delivery,'synthetic-rev')
                    rows[-1][key]=original
                    json_file(work,rel,rows)

    def test_builds_records_only_archive_and_detects_changed_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp); work,delivery=self.fixture(base)
            archive=base/'review.zip'
            manifest=evidence.build(work,delivery,archive,'synthetic-rev')
            self.assertTrue(manifest['validation']['passed'])
            self.assertEqual(len(manifest['reels']),13)
            with ZipFile(archive) as z:
                self.assertIn('manifest.json',z.namelist())
                self.assertIn('records/Review/Journey.json',z.namelist())
                self.assertNotIn(evidence.MASTER_NAME,z.namelist())
                self.assertEqual(json.loads(z.read('manifest.json'))['revision'],'synthetic-rev')
            clip=delivery/'Chapters/01 - One petal.mp4'
            clip.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'differs from its check'):
                evidence.validate(work,delivery,'synthetic-rev')

    def test_incomplete_stage_indices_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            work,delivery=self.fixture(Path(tmp))
            sorted((work/'records/Stage').glob('*.json'))[-1].unlink()
            with self.assertRaisesRegex(ValueError,'three pinned stage indices'):
                evidence.validate(work,delivery,'synthetic-rev')

    def test_earlier_comparison_cannot_stand_in_for_the_joined_film(self):
        with tempfile.TemporaryDirectory() as tmp:
            work,delivery=self.fixture(Path(tmp))
            root=work/'records/Review'
            (root/'Journey.json').write_bytes((root/'West.json').read_bytes())
            with self.assertRaisesRegex(ValueError,'Continuity source differs'):
                evidence.validate(work,delivery,'synthetic-rev')

    def test_incomplete_inventory_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            work,delivery=self.fixture(Path(tmp))
            path=work/'records/Review/Lake.csv'
            path.write_text('\n'.join(path.read_text().splitlines()[:-1]))
            with self.assertRaisesRegex(ValueError,'Incomplete plate clock'):
                evidence.validate(work,delivery,'synthetic-rev')

    def test_original_ending_reel_receipt_cannot_be_swapped(self):
        with tempfile.TemporaryDirectory() as tmp:
            work,delivery=self.fixture(Path(tmp))
            receipt=work/'output/ending.checks.json'
            data=json.loads(receipt.read_text())
            data['sha256']='e'*64
            receipt.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'Reel changed after checking'):
                evidence.validate(work,delivery,'synthetic-rev')

    def test_chapter_check_uses_approved_master(self):
        with tempfile.TemporaryDirectory() as tmp:
            work,delivery=self.fixture(Path(tmp))
            path=work/'log/check-chapters'
            rows=path.read_text().splitlines()
            rows[0]=json.dumps({**json.loads(rows[0]),'source':'d'*64})
            path.write_text('\n'.join(rows))
            with self.assertRaisesRegex(ValueError,'different master'):
                evidence.validate(work,delivery,'synthetic-rev')

    def test_loose_cues_match_the_viewing_copies(self):
        with tempfile.TemporaryDirectory() as tmp:
            work,delivery=self.fixture(Path(tmp))
            (delivery/'Sound/One Petal - Journey.srt').write_bytes(b'other cues')
            with self.assertRaisesRegex(ValueError,'Screening receipt'):
                evidence.validate(work,delivery,'synthetic-rev')


if __name__=='__main__':
    unittest.main()
