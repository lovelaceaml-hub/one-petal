"""Bundle private Journey publication inputs and verify them in a clean room.

Do not put a link list, caption, image or private report in the source tree.
Use the source revision in the archive. Each path comes from a fixed set of
roles. The verifier never executes an archive member.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path, PurePosixPath
import json
import os
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlparse
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from west_bundle import pdfmatch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MAXSIZE=100*1024**2
NAMES=('Start here.pdf','Camera atlas.pdf','A film in 22 studies.pdf')
TABLES={'Arrivals':13,'City cameras':772,'Edit and delivery':27,'Light on the petal':109,
        'Parked vehicles':84,'Performance beats':8}
MAPS=('Hudson','Liberty','Manhattan','Boulevard')
STUDY=(1416,1462,1492,1558,1643,1692,1818,1912)
MANIFEST='Contents.json'
INFO='Open this folder.txt'


def require(test,error):
    if not test:
        raise ValueError(error)


def sha(data):
    return sha256(data).hexdigest()


def checked_path(name):
    require(0<len(name)<140 and not name.startswith('/') and
            str(PurePosixPath(name))==name and
            all(re.fullmatch('[A-Za-z0-9][a-zA-Z0-9. _-]*',s) for s in name.split('/')),
            'Bad path')


def folder(path):
    require(not path.resolve().is_relative_to(ROOT),'Use a private directory')


def read(p):
    folder(p)
    require(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=MAXSIZE,'File type or size')
    return p.read_bytes()


def https(adr):
    bits=urlparse(adr)
    require(bits.scheme=='https' and bits.hostname and not bits.username and not bits.password
            and not re.search(r'(?i)(token|credential|secret|signature|key)=',bits.query),
            'Use a normal address without credentials')


def confirm(files,layout=False):
    import csv, io
    def json_at(name):
        return json.loads(files[name])
    book=json_at('Designs.json')
    pictures=json_at('Frames/images.json')
    links=json_at('Guide links.json')
    require(book['proof']==pictures['proof']==layout,'Wrong layout state')
    require(book['profile']=='one-petal.realistic-3d.journey.1' and
            re.fullmatch('[0-9a-f]{40}',book['source_revision']),'Wrong edition')
    require(pictures['book']==sha(files['Designs.json']),'Wrong design key')
    require((pictures['base']==pictures['master'])==layout,'Wrong comparisons')
    require([a['code'] for a in book['designs']]==[f'OP{i:02d}' for i in range(1,23)],'Study sequence')
    for r in book['designs']:
        require(set(r['frames'])<=set(pictures['now']),'Missing source frame')
        require(set(r['techniques'])<=links['lessons'].keys(),'Missing technique')
    expected={f'{i:05d}.jpg' for i in pictures['now']}|{f'before{i:05d}.jpg' for i in pictures['then']}
    require(set(pictures['frames'])==expected and len(pictures['then'])==9,'Capture list')
    for name,expected_sha in pictures['frames'].items():
        require(sha(files['Frames/'+name])==expected_sha,'Changed illustration')
    for key,uri in {**json_at('Atlas links.json'),**links}.items():
        if key=='lessons':
            for mark in uri.values():
                https(mark['url'])
                https(mark['tutorial'])
                require(mark.get('timing') and mark.get('title'),'Missing teaching note')
        else:
            https(uri)
    require(list(json_at('Plans/paths.json'))==list(MAPS),'Camera order')
    for key,size in TABLES.items():
        table=list(csv.reader(io.StringIO(files['Timing/'+key+'.csv'].decode('utf8'))))
        require(len(table)==size+1 and all(len(row)==len(table[0]) for row in table),key+' rows')
    if not layout:
        status=json_at('Assembly.json')
        require((status['master'],status['source'],status['mode'],status['frames'],
                 status['replaced'],status['retained'])==
                (pictures['master'],pictures['base'],'release',3888,1692,2196),'Master and book mismatch')
        require(len(status['reels'])==13,'Reel count')
        require(len({links['ch%02d'%n] for n in range(1,8)})==7,'Link all seven chapters')
        # Guide address is added only after publishing it. This avoids a link to itself.
        index=json_at('Index links.json')
        require(index['film']==links['film'],'Screening link')
        for v in index.values():
            https(v)
    return book['source_revision']


def collect(options):
    captures=options.frames
    paths={'Frames/images.json':captures/'images.json','Designs.json':options.book,
           'Guide links.json':options.links,'Atlas links.json':options.atlas/'maplinks.json',
           'Plans/paths.json':options.atlas/'planB/paths.json'}
    for i in STUDY:
        paths[f'Study/{i:05d}.jpg']=options.atlas/'captures'/f'{i:05d}.jpg'
    for key in MAPS:
        paths['Plans/'+key+'.png']=options.atlas/'planB'/(key+'.png')
    for key in TABLES:
        paths['Timing/'+key+'.csv']=options.timing/(key+'.csv')
    if not options.layout:
        paths['Assembly.json']=options.assembly
        paths['Index links.json']=options.index
    for src in captures.glob('*.jpg'):
        if not re.fullmatch(r'(before)?[0-9]{5}\.jpg',src.name):
            raise ValueError('Unexpected capture. Use a clean folder')
        paths['Frames/'+src.name]=src
    files={k:read(v) for k,v in paths.items()}
    rev=confirm(files,options.layout)
    files[INFO]=(
        'ONE PETAL    /    JOURNEY    /    PRIVATE STUDIO INPUTS\n\n'
        'The film and editable Blender scenes live in their own folders.\n'
        'Keep these references private. Do not commit the extracted files or their links.\n\n'
        'Open the source revision '+rev+'. Use docs/studio/builders/README.md.\n'
        'The guide uses Frames, the master receipts, Designs and Guide links.\n'
        'Compare the same picture numbers in Frames and the earlier images prefixed before.\n'
        'Study and Plans contain the early camera atlas materials. The measured data lives in Timing.\n'
        'A camera entry is local to its own set. Frame numbers are zero-based at 24 fps.\n'
        'All eight study images come from the camera check. The finished film can differ.\n'
        'Use the separate production record for the exact edit decisions and release evidence.\n'
    ).encode()
    return files,rev


def verify(archive,layout=False):
    folder(archive)
    require(archive.is_file() and 0<archive.stat().st_size<=MAXSIZE,'Unexpected stored size')
    with ZipFile(archive) as z:
        entries=z.infolist()
        require(len(entries)<240 and sum(f.file_size for f in entries)<=MAXSIZE,'Unexpected expanded size')
        require(len(set(z.namelist()))==len(entries),'Duplicate member')
        for info in entries:
            checked_path(info.filename)
            require((info.external_attr>>16)&0o170000==0o100000,'Regular files only')
        manifest=json.loads(z.read(MANIFEST))
        require(manifest['layout']==layout and manifest['edition']=='Journey','Wrong release')
        require(z.namelist()==[MANIFEST,*sorted(manifest['files'])],'Member list')
        data={}
        for name,record in manifest['files'].items():
            blob=z.read(name)
            require(sha(blob)==record['sha256'] and len(blob)==record['bytes'],'Digest mismatch')
            data[name]=blob
    require(confirm(data,layout)==manifest['source'],'Revision mismatch')
    return data,manifest


def reopen(path,stage,layout,compare=None):
    files,meta=verify(path,layout)
    stage.mkdir(exist_ok=False)
    for name,blob in files.items():
        p=stage/name
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:
            f.write(blob)
        require(sha(read(p))==meta['files'][name]['sha256'],'Restored bytes')
    def rebuild(i,script,*parts,proof=False):
        out=stage/NAMES[i]
        subprocess.run([sys.executable,str(HERE/script),*[str(stage/q) for q in parts],str(out),
                        *(['--proof'] if proof else [])],check=True)
        if compare:
            pdfmatch(out,compare[i])
        else:
            require(sha(read(out))==meta['reference_pdf'][NAMES[i]],
                    'PDF bytes differ. Use matching fonts and software or compare text, pictures and links.')
    rebuild(0,'journeystart.py','Frames','Guide links.json' if layout else 'Index links.json',proof=layout)
    rebuild(1,'journeyatlas.py','Plans','Study','Atlas links.json',proof=True)
    rebuild(2,'journeyguide.py','Designs.json','Frames','Guide links.json',proof=layout)
    print('Reopened',len(files),'inputs and all three publications',flush=True)


def create(options):
    dest=options.output
    folder(dest)
    require(not dest.exists(),'Keep the existing package')
    files,revision=collect(options)
    compare=(options.start,options.maps,options.guide)
    pdf_refs={name:sha(read(p)) for name,p in zip(NAMES,compare,strict=True)}
    info=dict(edition='Journey',layout=options.layout,source=revision,reference_pdf=pdf_refs,
              files={k:dict(bytes=len(v),sha256=sha(v)) for k,v in files.items()})
    meta=(json.dumps(info,indent=2,sort_keys=True)+'\n').encode()
    require(sum(map(len,files.values()))+len(meta)<MAXSIZE,'Publication inputs too large')
    with TemporaryDirectory(dir=dest.parent) as root:
        root=Path(root)
        store=root/'Book.zip'
        with ZipFile(store,'x',compression=ZIP_DEFLATED) as z:
            for name in [MANIFEST,*sorted(files)]:
                checked_path(name)
                member=ZipInfo(name,date_time=(2000,1,1,0,0,0))
                member.external_attr=0o100600<<16
                z.writestr(member,meta if name==MANIFEST else files[name],compress_type=ZIP_DEFLATED)
        reopen(store,root/'Test',options.layout,compare)
        os.link(store,dest)
    print('Verified',dest.stat().st_size,'bytes',sha(read(dest)),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='task',required=True)
    new=sub.add_parser('pack')
    for flag in ['frames','book','links','atlas','timing','start','maps','guide','output']:
        new.add_argument(flag,type=Path)
    new.add_argument('--layout',action='store_true')
    new.add_argument('--assembly',type=Path)
    new.add_argument('--index',type=Path)
    use=sub.add_parser('open')
    use.add_argument('archive',type=Path)
    use.add_argument('empty',type=Path)
    args=cli.parse_args()
    if args.task=='pack':
        if not args.layout and not (args.assembly and args.index):
            cli.error('Provide a release receipt and the final start page links')
        create(args)
    else:
        folder(args.empty)
        reopen(args.archive,args.empty,False)
