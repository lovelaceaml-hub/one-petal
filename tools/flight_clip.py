"""Check the complete Flight 1 against the saved lighting and score only."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

import kit
import job
import native_light

FIRST, LAST = 282, 1070
SIZE = '1920x1080'


def request(env):
    expected = dict(SECTION='all', RANGE='282-1070', STEP='1', SIZE=SIZE, QUALITY='final',
                    KEEP='same', OWNER_RUN='true', NATIVE_REVIEW='true', CLIP_SIZES=SIZE)
    if any(env.get(k) != v for k, v in expected.items()):
        raise ValueError('Only a matching owner review of frames 282 to 1070 is permitted')


def score_args(first, count):
    start = first * 2000
    return ['-i', job.SOUND, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-tag:v', 'hvc1',
            '-af', 'atrim=start_sample=%d:end_sample=%d,asetpts=PTS-STARTPTS' % (start, start + count * 2000),
            '-c:a', 'alac', '-sample_fmt', 's32p', '-video_track_timescale', '24000', '-movie_timescale', '24000',
            '-map_metadata', '-1']


def verify(path, first, count):
    env = kit.no_token()
    info = subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', path], env=env)
    video, audio = json.loads(info)['streams']
    if ((video['codec_name'], video['pix_fmt'], video['width'], video['height'], video['avg_frame_rate'],
         video['color_space'], int(video['nb_frames'])) != ('hevc', 'yuv420p10le', 1920, 1080, '24/1', 'bt709', count)
            or audio['codec_name'] != 'alac' or audio['sample_rate'] != '48000' or audio['channels'] != 2):
        raise ValueError('Incorrect review format or duration')
    def digest(file, *args):
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-xerror', '-nostdin', '-i', file,
                                       '-map', '0:a:0', *args, '-f', 's24le', '-'], env=env)
        if len(raw) != count * 2000 * 6:
            raise ValueError('Incorrect number of samples')
        return hashlib.sha256(raw).digest()
    trim = 'atrim=start_sample=%d:end_sample=%d' % (first*2000, (first+count)*2000)
    if digest(job.SOUND, '-af', trim) != digest(path):
        raise ValueError('The private draft must contain only the original score at the right time')
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-nostdin', '-i', path,
                    '-map', '0:v:0', '-f', 'null', '-'], check=True, env=env)


def main():
    request(os.environ)
    kit.stop_together()
    if kit.sha(job.SOUND) != '9ecbf11c027d4f4b83cc71b489940bd39b35aaa9558b07d8515d5ba015e35a7c':
        raise ValueError('The supplied score changed')
    store = kit.Store(kit.DATA_TAG)
    name = 'light-%s.npy' % kit.key('petal')
    if name not in store.list():
        raise ValueError('The measured light for this flight has not been saved')
    with tempfile.TemporaryDirectory(dir=os.environ.get('RUNNER_TEMP')) as tmp:
        table = Path(tmp) / name
        store.get(name, tmp)
        if not store.dir and store.gh('api', store.files[name][2], '--jq', '.digest').strip() != 'sha256:' + kit.sha(table):
            raise ValueError('Lighting checksum mismatch')
        os.environ['ONE_PETAL_LIGHT'] = str(table)
        native_light.light.tables.cache_clear()
        rows = native_light.light.tables()[0]
        if len(rows) != len(native_light.FRAMES):
            raise ValueError('Incomplete light')
        job.join(flight=True)


if __name__ == '__main__':
    main()
