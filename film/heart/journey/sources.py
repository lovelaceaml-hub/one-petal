"""Preserve the new editable scenes, linked inputs and evaluated exports.

Work offline in a separate output directory. The original archives stay in
their existing library. Both builders and the verifier take absolute paths.
The recovery command only restores the supplied Journey files. Reference
sets and motion have their own checked loaders.
"""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import os
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

PACKS = {
 'harbor': ('01 - Island and waterfront.zip', (
    'liberty/Liberty.blend', 'liberty/journey.npz', 'liberty/garden.npz',
    'nyc/survey.zip', 'nyc/cove.blend', 'nyc/cove.npz', 'Harbor notes and sources.txt')),
 'strip': ('02 - Strip and lake.zip', (
    'strip/Boulevard.blend','strip/camera.npy','strip/mesh/detail3d.bin','strip/mesh/practicals.bin')),
 'cast': ('03 - Arriving together.zip', (
    'walk/output/One Petal - Arriving together.blend','walk/output/One Petal - Cast and fleet.json',
    'walk/soles-v2.json','walk/greeting-motion.json','walk/daylight/company/inputs.json')),
}
MANIFEST='Journey source record.json'
GUIDE='Read first.txt'
CREDIT='Source notice.txt'
HASHES='SHA256.txt'
EXTRA=(MANIFEST,GUIDE,CREDIT,HASHES)
ROOT=Path(__file__).resolve().parents[3]
BASIS={
    'harbor': 'Start with the West city data and Harbor sources. Keep the bronze and fort credits. '
    'The new survey.zip contains 22 tile records and a projected numeric extract. Retain its notice. '
    'The cove and Liberty Blender workspaces contain editing context. Exported geometry, the '
    'water renderer and the shared lens produce the final images. Preserve the new island and '
    'statue as a pair. Load with Blender 5.3.1.',
    'strip': 'Restore the West district materials and aerial pictures first. This is the editable '
    'addition, camera, practical lamps and exported triangles. Regenerate the measured district '
    'before compositing. Use Blender 4.3.2 for this set. Recheck the 344 camera samples, the six '
    'aerial exposures, the terrace and the window crossing. Keep the strip/mesh folder during spray.',
    'cast': 'Start with Morning set 01, 02, 09, 10 and 11 plus the original wardrobe and walk sources. '
    'Use the six Journey motion ZIPs for the actual rendered changes. The 13 keyed figures in '
    'Blender 5.3.1 are a movement study. Frame 1 corresponds to film frame 3528. Copy any changes '
    'in intent back to performance.py before running the Cycles solver. The sole report checks '
    'actual planted shoes. The small greeting file is a short exposure check only. The company '
    'manifest fingerprints the three empty exposures and the source used for the motion.'}
MASTER='7f48f72492709123dc3cd38223ee6e7d09a8bb5ae981af7f9a25300edf4f5456'
MIX='e654c1ce242a46472887364099caaa6e76bfb4a249d500b67e9890c975ed6b21'
SURVEY='36f61e268edaaef54284af4b7504909ae9203d1e62dec7e498fd5405e879369e'


def digest(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def checked(test, detail):
    if not test:
        raise ValueError(detail)


def readme(k,revision):
    return ('One Petal    /    Journey    /    Private source\n\n'+BASIS[k]+
        '\n\nPreserve directory names. The film uses 1920 by 1080 at 24 fps. All ranges in the '
        'source record exclude the stop. Match SHA-256 with the separate manifest before use. '
        'Use a new work folder, with no previous exports in it. Unpack the earlier source sets '
        'once. Keep the active repository free of media.\n\nProduction code  '+revision+
        '\nRebuild  film/heart/journey/README.md\nStudy  docs/studio/journey/PLAYBOOK.md\n'
        'Release  film/heart/journey/EFFECTS.md\n\n'
        'Open .blend files with automatic script execution disabled. Keep the source attribution '
        'and license ledgers together with the original inputs and any future derivatives. '
        'No map or photograph is a supplied projection texture.\n').encode()


def put(z,name,data):
    item=ZipInfo(name,(2026,12,28,0,0,0))
    item.compress_type=ZIP_STORED if name.endswith(('.npz','.zip','.blend')) else ZIP_DEFLATED
    item.external_attr=0o100600<<16
    z.writestr(item,data)


def record(work,library):
    # Store checksums and existing library-relative paths only.
    west=library/'Final/West'
    morning=library/'Final/Morning/Finishing'
    paths=[west/'One Petal - West Master.mp4',west/'One Petal - West.wav',west/'One Petal - West.srt',
        west/'Finishing/West city inputs.zip',west/'Finishing/West aerial inputs.zip',
        west/'Finishing/West pickup.zip',library/'Recovery/Heart - harbor sources.zip',
        morning/'Walking motion and model sources.zip',morning/'Studio inputs.zip']
    for n in (1,2,9,10,11):
        path,=(morning/'Morning set').glob(f'{n:02d} - *.zip')
        paths.append(path)
    previous={p.relative_to(library).as_posix():digest(p) for p in paths}
    checked(list(previous.values())[:2]==[MASTER,MIX],'Incorrect earlier picture or mix')
    with ZipFile(paths[6]) as z:
        f=[name for name in z.namelist() if name.endswith(('.glb','maps.zip'))]
        checked(len(f)==156 and all(z.read(n)==(work/'original'/n).read_bytes() for n in f),
                'Original model or survey file differs')
    from heart.west import inputs
    for kind,path in zip(('city','aerial'),paths[3:5]):
        inputs.verify(path,stage=work/'stage')
        with ZipFile(path) as z:
            for n in inputs.CATEGORIES[kind]:
                checked(z.read(n)==(work/n).read_bytes(),'West input differs '+n)
    # All shared resources have their own original packs. Keep just the
    # fingerprints with the Journey edit for checking a fresh reconstruction.
    staged=inputs.hashes(work/'stage',inputs.STAGED)
    district=inputs.hashes(work/'strip/mesh',inputs.RENDER)
    with ZipFile(work/'nyc/survey.zip') as z:
        checked(sha256(z.read('shapes.json')).hexdigest()==SURVEY,'Wrong river survey')
        checked(len(z.read('tiles.csv').splitlines())==23,'Incomplete survey ledger')
        notice=z.read('attribution.txt').decode()
    return previous,staged,district,notice


def verify(path,k,digest_wanted=None,work=None,restore=None):
    if digest_wanted is not None:
        checked(digest(path)==digest_wanted,'Source file digest mismatch')
    with ZipFile(path) as z:
        members=(*PACKS[k][1],*EXTRA)
        checked(z.namelist()==list(members),'Mismatched or repeated members')
        checked(sum(i.file_size for i in z.infolist())<=100*1024**2,'Unexpected archive expansion')
        info=json.loads(z.read(MANIFEST))
        checked(info.get('edition')=='Journey' and info['group']==k,'Unexpected edition')
        checked(re.fullmatch('[a-f0-9]{40}',info['code']),'Invalid revision')
        checked(z.read(GUIDE)==readme(k,info['code']),'Wrong edition guidance')
        rows=[]
        for name in members[:-1]:
            data=z.read(name)
            fingerprint=sha256(data).hexdigest()
            rows.append(fingerprint+'  '+name+'\n')
            if name not in EXTRA:
                checked(fingerprint==info['files'][name], 'Member differs '+name)
                if work:
                    checked(data==(work/name).read_bytes(),'Restored source differs '+name)
        checked(z.read(HASHES)==''.join(rows).encode(),'Internal checks failed')
        if restore:
            for name in members[:-len(EXTRA)]:
                dest=restore/name
                checked(dest.resolve().is_relative_to(restore.resolve()),'Outside recovery folder')
                dest.parent.mkdir(exist_ok=True,parents=True)
                with dest.open('xb') as f:
                    f.write(z.read(name))
                checked(digest(dest)==info['files'][name],'Write mismatch')
        return info


def build(target,work,library,revision):
    checked(re.fullmatch('[a-f0-9]{40}',revision),'Use the complete scene commit')
    checked(not target.resolve().is_relative_to(ROOT),'Use a private destination')
    target.mkdir(exist_ok=True,parents=True)
    previous,staged,district,notice=record(work,library)
    rows=[]
    with TemporaryDirectory(dir=target) as staging:
        for k,(filename,files) in PACKS.items():
            data={name:digest(work/name) for name in files}
            for name in files:
                src=work/name
                checked(not src.is_symlink() and src.resolve().is_relative_to(work.resolve()),'Source path')
            info=dict(edition='Journey',code=revision,group=k,files=data,
                shared_library=previous,source_materials=staged,street_buffers=district,
                lens=dict(frame_rate=24,dimensions=[1920,1080],harbor=[1296,1724,48],
                          boulevard=[[1660,1860,48],[1860,2004,64]],relight=[1296,1997,64],
                          title=[3221,3313],arrival=[3528,3888],focus_px=8.55))
            comment='Keep the source and license records of the original releases. See the source ledger and the three scene handoffs.\n'
            if k=='harbor':
                comment+='\n'+notice+'\nThe port includes a reshaped sculpture, new copper finish, crown, base details and landscape. See Harbor notes and sources.txt.\n'
            if k=='cast':
                comment+='\nRetain the 100STYLE movement and MakeHuman model ledger from Morning with these keyed poses.\n'
            p=Path(staging)/filename
            with ZipFile(p,'x') as z:
                for name in files:
                    put(z,name,(work/name).read_bytes())
                put(z,MANIFEST,(json.dumps(info,indent=2,sort_keys=True)+'\n').encode())
                put(z,GUIDE,readme(k,revision))
                put(z,CREDIT,comment.encode())
                lines=''.join(sha256(z.read(n)).hexdigest()+'  '+n+'\n' for n in z.namelist())
                put(z,HASHES,lines.encode())
            checked(p.stat().st_size<100*1024**2,'Package size')
            verify(p,k,work=work)
            out=target/filename
            if out.exists():
                checked(digest(p)==digest(out),'Keep the previous edition and choose a new folder')
            else:
                os.link(p,out)
            rows.append(digest(out)+'  '+filename+'\n')
            print('Checked',k,len(files),'items',out.stat().st_size,'bytes',flush=True)
    sums=target/'Scene checksums.txt'
    if sums.is_file():
        checked(''.join(rows)==sums.read_text(),'Earlier manifest differs')
    else:
        with sums.open('x') as f:
            f.writelines(rows)


def recover(folder,root=None,work=None):
    from heart.journey.arrivals.restore import index
    checks=index(folder/'Scene checksums.txt')
    checked(list(checks)==[name for name,_ in PACKS.values()],'Mismatched scene list')
    if root:
        checked(not root.resolve().is_relative_to(ROOT),'Use a private destination')
        checked(not root.exists() or not any(root.iterdir()),'Use a fresh destination')
    versions=[]
    for k,(name,_) in PACKS.items():
        info=verify(folder/name,k,checks[name],work)
        versions.append(info['code'])
    checked(len(set(versions))==1,'Mixed scene versions')
    if root:
        for k,(name,files) in PACKS.items():
            verify(folder/name,k,checks[name],restore=root)
            for f in files:
                if work:
                    checked(digest(root/f)==digest(work/f),'Restore digest mismatch')
    print('Verified three source groups at',versions[0],flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='task',required=True)
    save=sub.add_parser('pack')
    save.add_argument('target',type=Path)
    save.add_argument('work',type=Path)
    save.add_argument('library',type=Path)
    save.add_argument('revision')
    check=sub.add_parser('check')
    check.add_argument('folder',type=Path)
    check.add_argument('--root',type=Path)
    check.add_argument('--work',type=Path)
    args=vars(cli.parse_args())
    (build if args.pop('task')=='pack' else recover)(**args)
