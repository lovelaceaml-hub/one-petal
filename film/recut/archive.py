"""Pack one private film into split ZIP volumes. Check it by streaming it back."""
from pathlib import Path
import argparse
import hashlib
import struct
import subprocess
import zlib


def verify(parts, source):
    # One stored, unencrypted file with the directory and end record on the last
    # disk. Verify disk numbers, offsets and lengths before reading the picture.
    with parts[-1].open('rb') as f:
        f.seek(-22,2)
        end=struct.unpack('<4s4H2LH',f.read(22))
        if end[:5]!=(b'PK\x05\x06',len(parts)-1,len(parts)-1,1,1) or end[-1]:
            raise ValueError('split directory')
        if end[6]+end[5]+22!=parts[-1].stat().st_size:
            raise ValueError('directory size')
        f.seek(end[6])
        entry=struct.unpack('<4s6H3L5H2L',f.read(46))
        if entry[0]!=b'PK\x01\x02' or entry[-4]!=0 or entry[-1]!=4:
            raise ValueError('central file entry')
        if f.read(entry[10])!=source.name.encode():
            raise ValueError('entry name')
    with parts[0].open('rb') as f:
        if f.read(4)!=b'PK\x07\x08':raise ValueError('missing split tag')
        local=struct.unpack('<4s5H3L2H',f.read(30))
        if local[0]!=b'PK\x03\x04' or local[2:4]!=(0,0) or local[1:10]!=entry[2:11]:
            raise ValueError('stored file header')
        if f.read(local[9])!=source.name.encode():raise ValueError('file name')
        skip=f.tell()+local[10]
    size=source.stat().st_size
    if entry[8:10]!=(size,size) or sum(p.stat().st_size for p in parts[:-1])+end[6]-skip!=size:
        raise ValueError('compressed length')
    hashed=hashlib.sha256()
    crc=0
    for n,path in enumerate(parts):
        with path.open('rb') as f:
            if n==0:f.seek(skip)
            limit=(end[6] if n==len(parts)-1 else path.stat().st_size)-f.tell()
            while limit:
                chunk=f.read(min(limit,1<<20))
                if not chunk:raise ValueError('truncated volume')
                hashed.update(chunk)
                crc=zlib.crc32(chunk,crc)
                limit-=len(chunk)
    with source.open('rb') as f:
        original=hashlib.file_digest(f,'sha256').hexdigest()
    if crc!=entry[7] or hashed.hexdigest()!=original:raise ValueError('restored file changed')
    return original


def pack(source, folder, megabytes=96, title='One Petal - Daylight', screening=False):
    source=source.resolve()
    folder=folder.resolve()
    folder.mkdir(exist_ok=True,parents=True)
    if any(folder.iterdir()):raise ValueError('Use a new folder')
    if not title or Path(title).name!=title or title in ('.','..'):raise ValueError('archive name')
    target=folder/(title+'.zip')
    subprocess.run(['zip','-X','-q','-0','-s',str(megabytes)+'m',str(target),source.name],
                   cwd=source.parent,check=True)
    volumes=sorted(folder.glob('*.z[0-9][0-9]'))
    if any(p.stem!=title or p.suffix!='.z%02d'%(j+1) for j,p in enumerate(volumes)):
        raise ValueError('part numbering')
    parts=volumes+[target]
    original=verify(parts,source)
    notes = 'Restore the screening.txt' if screening else 'Restore the master.txt'
    with (folder/notes).open('x') as f:
        print(title,file=f)
        print('Download all %d archive files into the same folder.'%len(parts),file=f)
        print('Keep the .z01 and later numbered files beside the .zip file.',file=f)
        print('Open %s with a split ZIP reader such as 7-Zip or Keka.'%target.name,file=f)
        print('The movie inside is %s.'%source.name,file=f)
        if screening:
            print('1920 x 1080, 24 fps, H.264, stereo AAC at 48 kHz. Optional English captions.',file=f)
        else:
            print('1920 x 1080, 24 fps, HEVC Main 10, lossless 24-bit stereo ALAC at 48 kHz.',file=f)
        print('\nSHA-256 of the extracted movie\n'+original+'  '+source.name,file=f)
        print('\nSHA-256 of each volume',file=f)
        for path in parts:
            with path.open('rb') as src:
                print(hashlib.file_digest(src,'sha256').hexdigest()+'  '+path.name,file=f)
    print('Restored and checked',len(parts),'volumes',original)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('folder',type=Path)
    cli.add_argument('--megabytes',type=int,default=96)
    cli.add_argument('--title',default='One Petal - Daylight')
    cli.add_argument('--screening',action='store_true',
                     help='Label the recovery guide for a captioned 1080p AVC and AAC copy')
    pack(**vars(cli.parse_args()))
