"""Build a private, records-only Journey review archive.

Usage: python -m heart.journey.evidence WORK DELIVERY OUTPUT.zip REV

The archive carries checked records and a digest manifest. It does not copy
the large delivery movies, WAV, stills, chapters, or motion study movies.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

REELS = ((298,346),(666,762),(816,912),(984,1080),(1152,1200),(1200,1296),
         (1296,1368),(1368,1536),(1536,1692),(1692,1908),(1908,2004),
         (3203,3347),(3528,3888))
SILHOUETTES = (1296,1368,1536,1692,1908)
STAGE_INDEXES = {
    'world.fe28c4d9.json':'19e7058ee7fd53917ed31c31ff9be40316b5f6e545162050fef57e54f1f1df96',
    'bloom.5f8c1911.json':'dc19a145eba70bf01099db112868b5b4f25cf7b9df61fc41848fb8e2d46d83f2',
    'vegas.565d2b6f.json':'68de5331284c9df23b2ebbfb6f5674fd7300f3661189282aa9860e6fb8b6e71f',
}
CHAPTERS = {
    '01':(0,630,'One petal'), '02':(630,1278,'Mountains to seas'),
    '03':(1278,1764,'East to West'), '04':(1764,2137,'Las Vegas'),
    '05':(2137,2520,'One open door'), '06':(2520,3402,'Earth to the heart'),
    '07':(3402,3888,'Come and see'),
}
STUDIES = {
    'island':(1344,1620,'Liberty Island to the Hudson'),
    'glass':(1548,1848,'From the east to the west'),
    'return':(3528,3888,'Flower landing'), 'light':(2952,3420,'The heart'),
    'spark':(630,923,'Along the wall'), 'west':(1536,2004,'Manhattan to the Strip'),
    'ocean':(984,1296,'Paris to open water'),
}
STILLS = ('01 - Temple','08 - Church entrance','09 - Galaxy',
          '02 - Over the Great Wall','03 - Giza','04 - Paris','04b - At sea',
          '05 - Liberty Island','06 - The Hudson','06b - Lower Manhattan',
          '06c - A reflection','07 - Las Vegas Boulevard','07b - The fountains',
          '10 - Heart','11 - Arrivals','11b - First contact','12 - Blossom')
MASTER_NAME = 'One Petal - Journey Master.mp4'
PLAYBACK_NAME = 'One Petal - Journey.mp4'
COMPACT_NAME = 'One Petal - Journey Compact.mp4'
MIX_NAME = 'One Petal - Journey.wav'
PANELS = ((MASTER_NAME,0),(PLAYBACK_NAME,0),(COMPACT_NAME,0),
          ('Chapters/05 - One open door.mp4',CHAPTERS['05'][0]))


def _need(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def _file(root: Path, rel: str) -> Path:
    """Return an existing ordinary file under root, rejecting links."""
    p = root.joinpath(*PurePosixPath(rel).parts)
    _need(PurePosixPath(rel).is_relative_to('.') and '..' not in PurePosixPath(rel).parts,
          'Invalid relative input path')
    try:
        mode = p.lstat().st_mode
    except OSError as exc:
        raise ValueError('Missing required input: '+rel) from exc
    _need(stat.S_ISREG(mode), 'Expected a regular file: '+rel)
    _need(p.resolve().is_relative_to(root.resolve()), 'Input leaves its root: '+rel)
    return p


def _digest(path: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    size = 0
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
            size += len(block)
    return h.hexdigest(), size


def _json(root: Path, rel: str):
    try:
        return json.loads(_file(root, rel).read_text(encoding='utf-8'))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError('Invalid JSON: '+rel) from exc


def _rows(value, rel):
    _need(isinstance(value, list) and value, 'Empty or invalid report: '+rel)
    return value


def _sha(value, rel):
    _need(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None,
          'Invalid SHA-256 in '+rel)
    return value


def _check_record(work: Path, start: int, stop: int, assembly: dict) -> dict:
    name = 'ending.mp4' if start == 3528 else f'{start:04d}.mp4'
    rel = f"output/{'ending' if start == 3528 else f'{start:04d}'}.checks.json"
    movie = _file(work, f'output/{name}')
    note = _json(work, rel)
    pics = _rows(note.get('pictures'), rel)
    _need([r.get('frame') for r in pics] == list(range(start, stop)), 'Incomplete reel frames: '+rel)
    for row in pics:
        _sha(row.get('bgr48le_sha256'), rel)
    _need(len({r['bgr48le_sha256'] for r in pics})==stop-start,
          'Duplicate encoder input samples: '+rel)
    digest, size = _digest(movie)
    if start == 3528:
        _need((note.get('width'),note.get('height'),note.get('fps')) == (1920,1080,24),
              'Wrong finishing format: '+rel)
        _need(note.get('aperture_px') == 8.55 and note.get('foreground_samples') == 48,
              'Wrong finishing lens receipt: '+rel)
        _need(all(re.fullmatch(r'[0-9a-f]{64}',r.get('foreground_sha256','')) for r in pics),
              'Missing foreground receipt: '+rel)
    else:
        _need((note.get('first'),note.get('stop'),note.get('packets')) == (start,stop,stop-start),
              'Wrong reel clock or packet count: '+rel)
    _need(digest == _sha(note.get('sha256'),rel), 'Reel changed after checking: '+rel)
    recorded = assembly.get('reels',{}).get(str(start),assembly.get('reels',{}).get(start))
    _need(digest == _sha(recorded, 'log/assemble'), 'Reel differs from assembly: '+rel)
    return {'path':f'output/{name}', 'sha256':digest, 'bytes':size,
            'receipt':rel, 'frames':stop-start}


def _receipt_sets(work: Path, delivery: Path):
    records = []
    review_json = ('West.json','Journey.json','Spiral West.json','Spiral Journey.json','Stills.json',
                   'Windows Master.json','Windows Compact.json','Television.json',
                   *(f'Silhouette {n}.json' for n in SILHOUETTES))
    for name in review_json:
        records.append(f'records/Review/{name}')
    for name in ('Harbor.csv','Lake.csv','Arrivals.csv'):
        records.append(f'records/Review/{name}')
    stage = work/'records'/'Stage'
    try:
        entries = sorted(p.name for p in stage.iterdir() if p.is_file() and p.suffix.lower()=='.json')
    except OSError as exc:
        raise ValueError('Missing three pinned stage indices') from exc
    _need(set(entries)==set(STAGE_INDEXES), 'Expected the three pinned stage indices')
    records.extend(f'records/Stage/{n}' for n in entries)
    for start,stop in REELS:
        name = 'ending' if start == 3528 else f'{start:04d}'
        records.append(f'output/{name}.checks.json')
    records.extend(f'log/{n}' for n in ('assemble','check-chapters','check-studies','screen-full','screen-small'))
    records.extend(('records/Journey.txt','records/source-recovery.md'))
    for rel in records:
        _file(work,rel)
    return records


def _csv_check(path: Path, rel: str):
    try:
        with path.open(encoding='utf-8',newline='') as f:
            rows = list(csv.reader(f))
    except (UnicodeError, csv.Error) as exc:
        raise ValueError('Invalid CSV: '+rel) from exc
    _need(len(rows)>1 and rows[0] and len(set(rows[0]))==len(rows[0]), 'Empty or invalid CSV: '+rel)
    _need(all(len(r)==len(rows[0]) for r in rows[1:]), 'Ragged CSV: '+rel)
    first,stop={'Harbor':(1296,1724),'Lake':(1660,2004),'Arrivals':(3535,3888)}[path.stem]
    _need({'frame','rate','sha256'} <= set(rows[0]),'Missing inventory keys: '+rel)
    data=[dict(zip(rows[0],row)) for row in rows[1:]]
    _need([r['frame'] for r in data]==[str(i) for i in range(first,stop)]
          and all(r['rate']=='24' for r in data),'Incomplete plate clock: '+rel)
    _need(len({_sha(r['sha256'],rel) for r in data})==stop-first,'Repeated plate: '+rel)


def _jsonl(path: Path, rel: str):
    result=[]
    try:
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.strip():
                result.append(json.loads(line))
    except (UnicodeError,json.JSONDecodeError) as exc:
        raise ValueError('Invalid JSON lines: '+rel) from exc
    return result


def _delivery_file(delivery: Path, rel: str):
    p = _file(delivery,rel)
    digest,size=_digest(p)
    return {'path':rel,'sha256':digest,'bytes':size}


def validate(work: Path, delivery: Path, revision: str):
    _need(re.fullmatch(r'[A-Za-z0-9._-]{1,80}',revision) is not None, 'Revision must be a short safe label')
    work,delivery=work.resolve(),delivery.resolve()
    _need(work.is_dir() and delivery.is_dir(), 'WORK and DELIVERY must be directories')
    records=_receipt_sets(work,delivery)
    for rel in records:
        if rel.endswith('.csv'):
            _csv_check(_file(work,rel),rel)
    stage_files=[r for r in records if r.startswith('records/Stage/')]
    for rel in stage_files:
        value=_json(work,rel)
        _need(isinstance(value,dict) and isinstance(value.get('parts'),list), 'Invalid pinned index: '+rel)
        _need(_digest(_file(work,rel))[0]==STAGE_INDEXES[Path(rel).name], 'Pinned index digest differs: '+rel)

    master=_delivery_file(delivery,MASTER_NAME)
    mix=_delivery_file(delivery,'Sound/'+MIX_NAME)
    captions=_delivery_file(delivery,'Sound/One Petal - Journey.srt')
    full=_delivery_file(delivery,PLAYBACK_NAME)
    compact=_delivery_file(delivery,COMPACT_NAME)
    assemble=_json(work,'log/assemble')
    _need(assemble.get('mode')=='release' and assemble.get('frames')==3888,
          'Assembly is not a complete release')
    _need(assemble.get('master')==master['sha256'] and assemble.get('mix')==mix['sha256'],
          'Assembly does not match delivered master and WAV')
    _need(assemble.get('ranges')==[list(r) for r in REELS], 'Assembly reel set is stale or incomplete')
    _need((assemble.get('retained'),assemble.get('replaced'))==(2196,1692),
          'Assembly frame accounting is inconsistent')
    _need(assemble.get('checked')=='All packet hashes, joins, decoded picture and 24-bit sound',
          'Assembly receipt lacks full validation')
    _sha(assemble.get('source'),'log/assemble')
    _need(re.fullmatch(r'SHA256=[0-9a-f]{64}',assemble.get('pcm','')) is not None,
          'Invalid decoded PCM receipt')
    reels=[_check_record(work,a,b,assemble) for a,b in REELS]
    reel_notes={}
    for start,stop in REELS:
        name='ending.checks.json' if start==3528 else f'{start:04d}.checks.json'
        reel_notes[start]=_json(work,'output/'+name)

    # Each scan with a source digest must agree with its current source.
    for start in SILHOUETTES:
        rel=f'records/Review/Silhouette {start}.json'
        note=_json(work,rel)
        stop=dict(REELS)[start]
        _need((note.get('first'),note.get('stop'))==(start,stop), 'Stale silhouette range: '+rel)
        rows=_rows(note.get('pictures'),rel)
        _need([r.get('frame') for r in rows]==list(range(start,stop)), 'Incomplete silhouette report: '+rel)
        _need(note.get('sha256')==next(x['sha256'] for x in reels if x['path']==f'output/{start:04d}.mp4'),
              'Silhouette source reel changed: '+rel)
    for label in ('Spiral West','Spiral Journey'):
        rel=f'records/Review/{label}.json'; note=_json(work,rel)
        measured=note.get('measured',{})
        _need((measured.get('first'),measured.get('stop'),measured.get('pictures'))==(2895,3037,142),
              'Stale spiral interval: '+rel)
        _sha(note.get('master'),rel)
        if label=='Spiral West':
            _need(note.get('master')==assemble['source'], 'Spiral West report uses a different source master')
        else:
            _need(note.get('master')==master['sha256'], 'Spiral report uses a different master')
    stills=_rows(_json(work,'records/Review/Stills.json'),'records/Review/Stills.json')
    _need([r.get('file') for r in stills]==[n+'.png' for n in STILLS], 'Stills receipt set or order changed')
    still_frames=(None,None,None,705,857,1034,1252,1462,1558,1643,1692,1818,1912,3258,3633,3731,3887)
    still_files=[]
    for row,frame in zip(stills,still_frames):
        _sha(row.get('sha256'),'records/Review/Stills.json')
        rel='Stills/'+row['file']; item=_delivery_file(delivery,rel)
        _need(item['sha256']==row['sha256'], 'Delivered still differs from receipt: '+rel)
        _need(row.get('frame')==frame, 'Still frame mapping changed: '+rel)
        if frame is not None:
            start=next(a for a,b in REELS if a<=frame<b)
            picture=reel_notes[start]['pictures'][frame-start]
            _need(row.get('bgr48le_sha256')==picture.get('bgr48le_sha256'),
                  'Still pixels differ from reel receipt: '+rel)
        still_files.append(item)
    for name in ('West','Journey'):
        rel=f'records/Review/{name}.json'; note=_json(work,rel)
        _need((note.get('first'),note.get('stop'),note.get('fps'),note.get('pictures'))==(0,3888,24,3888),
              'Incomplete continuity report: '+rel)
        _need([r.get('frame') for r in note.get('frames',[])]==list(range(3888)),
              'Continuity report has incomplete frame rows: '+rel)
        _need(note.get('source')==assemble['source' if name=='West' else 'master'],
              'Continuity source differs: '+rel)
    previous=None
    for name,movie in (('Master',master),('Compact',compact)):
        rel=f'records/Review/Windows {name}.json'; note=_json(work,rel)
        _need(note.get('source')==movie['sha256'],'Window study checks another film: '+rel)
        camera=_sha(note.get('camera'),rel)
        _need(not previous or previous==camera,'Camera changed between screenings')
        previous=camera
        rails=note.get('rails',[])
        _need([r.get('frame') for r in rails]==list(range(1686,1725)) and
              all(r.get('maximum_loss')==0 for r in rails[-3:]),'Office mask: '+rel)
        for plane in ('near','far'):
            frames=note.get('windows',{}).get(plane,{}).get('rows',[])
            _need([r.get('frame') for r in frames]==list(range(1848,1873)),
                  'Window sequence incomplete: '+rel)

    chapter_results=_jsonl(_file(work,'log/check-chapters'),'log/check-chapters')
    study_results=_jsonl(_file(work,'log/check-studies'),'log/check-studies')
    expected=[]
    for key,(first,stop,title) in CHAPTERS.items():
        expected.append((key,first,stop,f'Chapters/{key} - {title}.mp4'))
    for key,(first,stop,title) in STUDIES.items():
        expected.append((key,first,stop,f'Studio/Studies/Motion/{title}.mp4'))
    checked_outputs=[]
    for items,group in ((chapter_results,CHAPTERS),(study_results,STUDIES)):
        _need(len(items)==len(group), 'Incomplete playback verification log')
        names=set()
        for row in items:
            key=row.get('key')
            _need(key in group and key not in names, 'Unexpected or duplicate playback key')
            names.add(key)
            first,stop,_=group[key]
            _need((row.get('first'),row.get('stop'),row.get('basis'))==(first,stop,'joined master'),
                  'Playback check is stale or used an early splice: '+str(key))
            _need(row.get('source')==master['sha256'],'Playback check used a different master: '+str(key))
            rel=next(p for k,a,b,p in expected if k==key and (a,b)==(first,stop))
            item=_delivery_file(delivery,rel)
            _need(item['sha256']==row.get('sha256') and item['bytes']==row.get('bytes'),
                  'Playback file differs from its check: '+rel)
            _need(row.get('pictures')==stop-first and row.get('min_ssim',0)>.90,
                  'Playback picture comparison is incomplete: '+rel)
            _need(row.get('offset')==0 and row.get('windows',0)>0 and row.get('correlation',0)>.985,
                  'Playback audio comparison is incomplete: '+rel)
            checked_outputs.append(item)
    screen=[]
    for rel,media,want_compact in (('log/screen-full',full,False),('log/screen-small',compact,True)):
        raw=_file(work,rel).read_text(encoding='utf-8').strip()
        if want_compact:
            marker='Compact analysis passed'
            _need(raw.startswith(marker+'\n'), 'Compact analysis marker missing')
            raw=raw[len(marker):].strip()
        try: note=json.loads(raw)
        except json.JSONDecodeError as exc: raise ValueError('Invalid screen receipt: '+rel) from exc
        _need(note.get('source')==master['sha256'] and note.get('sha256')==media['sha256'],
              'Screening does not match the delivered master or playback file: '+rel)
        _need(note.get('bytes')==media['bytes'] and note.get('compact') is want_compact
              and note.get('captions')==19 and note.get('captions_default') is False
              and note.get('srt_sha256')==captions['sha256'],
              'Screening receipt is incomplete: '+rel)
        audio,video=note.get('audio',{}),note.get('video',{})
        _need(audio.get('samples')==7776000 and audio.get('checks',0)>0
              and audio.get('max_sample_offset')==0 and audio.get('minimum_correlation',0)>=.99
              and -16.2<=audio.get('lufs',0)<=-15.8 and audio.get('dBTP',0)<-1,
              'Screening audio check is incomplete: '+rel)
        _need(video.get('pictures')==3888 and video.get('min_ssim',0)>=.90,
              'Screening picture check is incomplete: '+rel)
        screen.append({'log':rel,'sha256':media['sha256'],'bytes':media['bytes'],
                       'compact':want_compact,'captions':19,'captions_default':False})

    panel_log='records/Review/Television.json'
    panels=_rows(_json(work,panel_log),panel_log)
    hashes={m['path']:m['sha256'] for m in [master,full,compact,*checked_outputs]}
    _need(len(panels)==len(PANELS),'Incomplete television checks')
    inset=_sha(panels[0].get('inset'),panel_log)
    for (path,start),row in zip(PANELS,panels):
        _need(row.get('movie')==hashes[path] and row.get('inset')==inset
              and (row.get('path'),row.get('start'))==(path,start),
              'Television check used a different movie or inset: '+path)
        _need((row.get('first'),row.get('stop'),row.get('count'),row.get('picture_rate'))
              ==(2232,2472,240,24) and 2232<=row.get('lowest_match_frame',0)<2472
              and .90<=row.get('min_luma_match',0)<=row.get('median_luma_match',0)<=1
              and row['median_luma_match']>=.97
              and -1<=row.get('median_five_seconds_off',1)<=.90,
              'Inspect television motion: '+path)

    # Inventory the two remaining fixed delivery groups, with no extras.
    chapter_paths=sorted(x[3] for x in expected if x[3].startswith('Chapters/'))
    study_paths=sorted(x[3] for x in expected if x[3].startswith('Studio/'))
    for directory,paths in (('Chapters',chapter_paths),
                            ('Studio/Studies/Motion',sorted(study_paths+['Studio/Studies/Motion/Two greetings.mp4']))):
        root=delivery/directory
        actual=sorted(str(p.relative_to(delivery).as_posix()) for p in root.rglob('*') if p.is_file())
        _need(actual==paths, 'Unexpected or missing delivery files in '+directory)
    greeting=_delivery_file(delivery,'Studio/Studies/Motion/Two greetings.mp4')
    greeting['status']='Silent acting comparison. Inventoried separately from the seven checked studies.'
    still_paths=sorted(p.relative_to(delivery/'Stills').as_posix()
                       for p in (delivery/'Stills').rglob('*') if p.is_file())
    _need(still_paths==sorted(n+'.png' for n in STILLS),
          'Unexpected or missing delivered stills')

    # Hash the complete selected record set before writing anything.
    record_manifest=[]
    payloads={}
    for rel in records:
        p=_file(work,rel); data=p.read_bytes(); digest=hashlib.sha256(data).hexdigest(); size=len(data)
        record_manifest.append({'path':rel,'sha256':digest,'bytes':size})
        payloads[rel]=data
    manifest={
        'format':'one-petal-journey-review-v1','revision':revision,
        'orientation':'Private review record archive. Media stay in the delivery folders. Use the hashes and sizes to identify each file.',
        'validation':{'passed':True,'reels':len(reels),'chapters':len(CHAPTERS),
                      'studies':len(STUDIES),'stills':len(STILLS),
                      'continuity_sources_and_clocks_match':True,
                      'spiral_west_source_match':True,'spiral_journey_master_match':True,
                      'reel_receipts_match_assembly':True,
                      'screenings_match_delivery':True,'television_prints':len(panels)},
        'assembly':{k:assemble[k] for k in ('mode','source','master','mix','frames','ranges','retained','replaced','pcm','checked')},
        'records':record_manifest,'reels':reels,
        'delivery':[master,mix,captions,full,compact,*still_files,*sorted(checked_outputs,key=lambda x:x['path']),greeting],
        'screenings':screen,
    }
    orientation=(f'# Journey review archive\n\nRevision `{revision}`. This private archive contains the selected review records, '
                 'the three pinned stage indices, reel checks, and machine-readable validation results. '
                 'The films, sound, stills, chapters and studies remain in DELIVERY. Their SHA-256 digests and byte sizes are in `manifest.json`.\n\n'
                 'The review includes both continuity reports, the spiral and window comparisons, the still and silhouette receipts, '
                 'the three review CSVs, assembly and screening logs, and chapter and study verification lines. '
                 'The silent comparison `Two greetings.mp4` has a separate inventory entry. '
                 'Six timing tables stay with the Studio input package. Both continuity reports match the '
                 'corresponding source digest and the complete 24 fps frame clock.\n')
    payloads['manifest.json']=json.dumps(manifest,indent=2,sort_keys=True,allow_nan=False).encode()+b'\n'
    payloads['README.md']=orientation.encode()
    return payloads,manifest


def build(work: Path, delivery: Path, output: Path, revision: str):
    payloads,manifest=validate(work,delivery,revision)
    _need(not os.path.lexists(output), 'Choose a new archive path')
    output.parent.mkdir(parents=True,exist_ok=True)
    fd,tmpname=tempfile.mkstemp(prefix='.journey-review-',suffix='.zip',dir=output.parent)
    os.close(fd)
    try:
        os.chmod(tmpname,0o600)
        with ZipFile(tmpname,'w',compression=ZIP_DEFLATED,compresslevel=6) as z:
            for name,data in sorted(payloads.items()):
                info=ZipInfo(name,(2026,12,28,0,0,0)); info.compress_type=ZIP_DEFLATED
                info.external_attr=0o100600<<16
                z.writestr(info,data)
        # Reopen and verify all archived bytes before atomic publication.
        with ZipFile(tmpname) as z:
            _need(set(z.namelist())==set(payloads), 'Archive member set changed')
            for name,data in payloads.items():
                _need(z.read(name)==data, 'Archive readback mismatch: '+name)
        _need(not os.path.lexists(output), 'Output appeared during archive build')
        os.link(tmpname,output)
        os.chmod(output,0o600)
    finally:
        if os.path.exists(tmpname): os.unlink(tmpname)
    return manifest


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path); parser.add_argument('delivery',type=Path)
    parser.add_argument('output',type=Path); parser.add_argument('revision')
    args=parser.parse_args(argv)
    manifest=build(args.work,args.delivery,args.output,args.revision)
    print(json.dumps({'records':len(manifest['records']),
                      'reels':len(manifest['reels']),'delivery_files':len(manifest['delivery']),
                      'validated':manifest['validation']['passed']},sort_keys=True))


if __name__=='__main__':
    main()
