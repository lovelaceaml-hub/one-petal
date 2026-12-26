"""Keep the validated opening and walkway images when changing to 1080p."""
from pathlib import Path
import io
import os
import tarfile
import tempfile

from PIL import Image
import kit
import check_frames


def reduce_archive(source, asset, section, frames, output):
    """Read only same-code PNGs. Check the source digest before decoding."""
    path = source.get(asset, output)
    if not source.dir:
        digest = source.gh('api', source.files[asset][2], '--jq', '.digest').strip()
        if digest != 'sha256:' + kit.sha(path):
            raise ValueError('Supersampled frame checksum mismatch')
    with tarfile.open(path, 'r:') as archive:
        for f in frames:
            member = archive.getmember('%05d.png' % f)
            if not member.isfile() or not 0 < member.size <= 50_000_000:
                raise ValueError('Bad source image')
            dest = output / member.name
            with Image.open(io.BytesIO(archive.extractfile(member).read())) as im:
                if im.format != 'PNG' or im.size != (3840, 2160) or im.mode != 'RGB':
                    raise ValueError('Wrong source dimensions or channels')
                im.resize((1920, 1080), Image.Resampling.LANCZOS).save(dest, compress_level=4)
            problem = check_frames.fault(dest, section, f, '1920x1080')
            if problem:
                raise ValueError(problem)


def transfer(section, missing, target):
    """No guessing across revisions, no use of previously compressed movies."""
    if section not in ('micro', 'vegas') or not missing:
        return 0
    source = kit.frame_store('3840x2160', 'final', section)
    have = kit.finished(source.list(), section, 'same')
    wanted = sorted(set(missing).intersection(have))
    if not wanted:
        return 0
    target.ensure('One Petal 1080p ' + section, 'Private review. Includes matching supersampled frames. Keep as draft.')
    for asset in sorted({have[f] for f in wanted}):
        frames = [f for f in wanted if have[f] == asset]
        with tempfile.TemporaryDirectory(dir=os.environ.get('RUNNER_TEMP')) as temp:
            reduce_archive(source, asset, section, frames, Path(temp))
            for run in kit.runs(frames):
                kit.store_frames(target, section, kit.key(section), kit.unrun(run), temp)
        print('Kept %s %s in 1080p' % (section, kit.tell(frames)), flush=True)
    if set(wanted).difference(kit.finished(target.list(), section, 'same')):
        raise ValueError('Saved review frames missing')
    return len(wanted)
