"""Store the six revised motion packs using the original Morning archive format."""
import argparse
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory

from heart.sunrise import HOME, inspect_motion, packs


def write(destination, company, root):
    # Use hard links inside the same private scratch volume only while
    # writing. The ZIPs hold independent copies and original relative names.
    destination.mkdir(parents=True,exist_ok=True)
    manifest = destination/'Motion checksums.txt'
    entries = []
    with TemporaryDirectory(dir=root) as scratch:
        temp = Path(scratch)
        (temp/'daylight/members').mkdir(parents=True)
        for title,names,compress in list(packs.content())[2:8]:
            for name in names:
                source = company/Path(name).name
                if source.is_symlink() or not source.is_file():
                    raise ValueError('Expected one regular exposure per frame')
                (temp/name).hardlink_to(source)
            target = destination/(title+'.zip')
            if not target.exists():
                packs.archive(target,names,temp,compress)
            packs.examine(target,names,compare=temp)
            with target.open('rb') as f:
                digest = file_digest(f,'sha256').hexdigest()
            entries.append(digest+'  '+target.name+'\n')
            print('Checked',title,target.stat().st_size,'bytes',flush=True)
    text = ''.join(entries)
    if manifest.exists():
        if manifest.read_text()!=text:
            raise ValueError('Existing archive manifest differs')
    else:
        with manifest.open('x') as f:
            f.write(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    opt = parser.parse_args()
    if opt.destination.resolve().is_relative_to(Path(__file__).resolve().parents[4]):
        parser.error('Choose a new private destination outside the checkout')
    company = HOME/'company'
    inspect_motion.inspect(company)
    write(opt.destination,company,HOME)


if __name__ == '__main__':
    main()
