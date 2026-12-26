"""Puts the finished mix with the voices under the finished film, at home. The picture is copied as it is, not encoded again.
python tools/add_sound.py [--earlier-galaxies] CLIP.mp4 MIX.wav OUT.mp4        writes OUT.mp4 and OUT.CREDITS.txt, where the voices are named
Both must be equally long and complete. The recordings, the mix and the film made here stay out of Git and off GitHub: tools/public_check.py stops a push that holds one."""
import json, os, subprocess, sys
import kit, job
FPS = kit.spec.FPS; HALF = .5 / FPS

def ff(*cmd):
    """What ffmpeg or ffprobe answers. If it fails, one sentence."""
    try: r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True)
    except FileNotFoundError: sys.exit('This needs the program "%s", which is not here.' % cmd[0])
    if r.returncode: sys.exit('%s could not read or write this: %s' % (cmd[0], ' '.join(r.stderr.decode(errors='replace').split())[-300:] or 'it gave no reason'))
    return r.stdout

def header(path, kind):
    """What a file says about its first picture or sound stream: (seconds, number of pictures or None). A file that broke off still says how long it once was."""
    q = json.loads(ff('ffprobe', '-v', 'error', '-select_streams', kind + ':0', '-show_entries', 'stream=duration,nb_frames:format=duration', '-of', 'json', path)); s = (q.get('streams') or [{}])[0]
    if not q.get('streams'): sys.exit('There is no %s in %s.' % ({'v': 'picture', 'a': 'sound'}[kind], path))
    return float(s.get('duration') or q['format']['duration']), int(s['nb_frames']) if s.get('nb_frames') else None

def pictures(path):
    """Every packet of the picture stream that is really there, with its time, its size and its sha256."""
    return [l for l in ff('ffmpeg', '-v', 'error', '-i', path, '-map', '0:v:0', '-c', 'copy', '-f', 'framehash', '-hash', 'sha256', '-').decode().splitlines() if not l.startswith('#')]

def heard(path):
    """Seconds of sound that are really there, counted after decoding. An MP3 says a little more than it holds."""
    header(path, 'a'); return len(ff('ffmpeg', '-v', 'error', '-i', path, '-map', '0:a:0', '-ac', '1', '-ar', '48000', '-f', 's16le', '-')) / 96000

def cut_off(path):
    """Whether the end of an mp4 file is missing. It is a row of boxes, and each one says how long it is."""
    at, size = 0, os.path.getsize(path)
    with open(path, 'rb') as f:
        if f.read(8)[4:] != b'ftyp': return False                    # another kind of file: the number of pictures has to do
        while at < size:
            f.seek(at); h = f.read(16); n = int.from_bytes(h[:4], 'big'); n = int.from_bytes(h[8:], 'big') if n == 1 else n or size - at
            if n < 8: return True
            at += n
    return at > size

def main(clip, mix, out, *, earlier_galaxies=False):
    folder = os.path.dirname(out) or '.'
    for p in clip, mix:
        if not os.path.isfile(p): sys.exit('This file is not there: ' + p)
    if not out.endswith('.mp4') or any(os.path.exists(out) and os.path.samefile(out, p) for p in (clip, mix)): sys.exit('The new film needs a name of its own that ends in .mp4.')
    if not os.path.isdir(folder): sys.exit('The folder for the new film is not there: ' + folder)
    if not os.access(folder, os.W_OK): sys.exit('Nothing can be written in the folder for the new film: ' + folder)
    said = header(clip, 'v')[1]; before = pictures(clip); n = len(before); v, a = n / FPS, heard(mix)
    if cut_off(clip) or (said or n) != n: sys.exit('%s: %d of %d pictures%s. The clip did not arrive complete, download it again.' % (clip, n, said or n, '' if (said or n) != n else ', and the end of the file is missing'))
    if abs(v - a) > HALF: sys.exit('The picture is %.3f s long (%d pictures, %d a second) and the sound %.3f s, so they do not belong together. The whole film is %.2f s.' % (v, n, FPS, a, kit.spec.DUR))
    text, short, doubts = job.credits(voices=True, earlier_galaxies=earlier_galaxies); new, name = out[:-4] + '.new.mp4', os.path.basename(out)[:-4] + '.CREDITS.txt'
    try:
        try: kit.run(['ffmpeg', '-v', 'error', '-y', '-i', clip, '-i', mix, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-metadata', 'title=One Petal',
                      '-metadata', 'comment=Credits. %s The full list is in %s.' % (short, name), '-movflags', '+faststart', new], stdin=subprocess.DEVNULL)
        except subprocess.CalledProcessError as e: sys.exit('ffmpeg stopped with code %d, so nothing was written. What it said stands above.' % e.returncode)
        if pictures(new) != before: sys.exit('The picture stream changed on the way, so nothing was written.')
        (x, _), (y, _) = header(new, 'v'), header(new, 'a')
        if abs(x - y) > HALF or abs(x - v) > HALF: sys.exit('In the new film the picture is %.3f s long and the sound %.3f s, so nothing was written.' % (x, y))
        with open(os.path.join(folder, name), 'w') as f: f.write(text)
        os.replace(new, out)
    finally:
        if os.path.exists(new): os.remove(new)
    print('%s: %.3f s, every one of the %d pictures is the same as in %s. The credits are in %s.' % (out, v, n, os.path.basename(clip), name))
    notes = [job.on_screen()] if earlier_galaxies else []
    notes += ['An open question in film/assets/SOURCES.csv: ' + d for d in doubts]
    if notes:
        print('Before a public showing' + chr(10) + chr(10).join(notes))

if __name__ == '__main__':
    kit.stop_together()
    old = sys.argv[1:2] == ['--earlier-galaxies']
    args = sys.argv[2:] if old else sys.argv[1:]
    if len(args) != 3:
        sys.exit(__doc__)
    main(*args, earlier_galaxies=old)
