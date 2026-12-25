"""Looks through everything a push would publish: the files of the folder, what is staged, every file of every commit on a branch or tag (deleted ones too), the commit texts, and the names and addresses in them. Files inside zip, npz, gz, bz2, xz and tar are read too.
PRIVATE_WORDS='name|other name' python tools/public_check.py      Prints file and rule only, never the match. The private words are given like this so that no file holds them.
A push needs two things: 0 problems, and a person who has looked at the lists above the last line. A rule cannot decide those."""
import bz2, collections, csv, functools, gzip, hashlib, io, lzma, os, re, struct, subprocess, sys, tarfile, tokenize, zipfile, zlib
MAIL = r'[A-Za-z0-9_%+-](?<!noreply)(?<!no-reply)(?<!\bgit)@(?!example\.|(?:[\w-]+\.)*no-?reply\.)(?:[A-Za-z0-9-]+\.)+'              # starts right before the @, which is much quicker in large files
RULES = {'email': MAIL + r'[A-Za-z]{2,24}\b',
         'key': r'(?i)(\bsk-[a-z0-9_-]{16,}|\bsk_[a-z0-9]{20,}|\bhf_[a-z0-9]{20,}|\bgh[pousr]_[a-z0-9]{20,}|github_pat_[a-z0-9_]{20,}|\bAKIA[0-9A-Z]{16}|\bAIza[0-9A-Za-z_-]{30,}|\bxox[abprs]-[\w-]{10,}|\beyJ[\w-]{10,}\.eyJ|-----BEGI[N] |\b[rs]k_(?:live|test)_[a-z0-9]{10,}|\bnpm_[a-z0-9]{30,}|\bglpat-[\w-]{20,}|\bya29\.[\w-]{20,}|hooks\.slack\.com/(?:services|workflows)/\w|discord(?:app)?\.com/api/webhooks/\d'
                r'|[?&;~](?:sig|signature|hmac|x-amz-signature|x-goog-signature)=[a-z0-9%/+_-]{20,}|\bAccountKey=[a-z0-9/+]{20,})',      # the last line: signed addresses of stored files
         'password or key': r'(?i)(?:api[_-]?key|secret|token|passw(?:or)?d)[\w-]{0,40}["\']?\s*[:=]\s*(?:["\'][^"\'\s]{12,}["\']|(?=\S*\d)[a-z0-9/+=_-]{16,}(?=\s|$))',
         'path of a private machine': r'/Users/[A-Za-z][\w.-]*/|/home/(?!runner/)[A-Za-z][\w.-]*/|/roo[t]/(?!\.fonts|\.local/share/fonts)|/tmp/[a-z]+-\d+/|(?i:\b[a-z]:\\{1,4}(?:users|documents and settings)\\{1,4}[^\\\s])',
         'private link': r'https?://(?:[\w-]+\.)*(?:(?:docs|drive|mail|photos)\.google\.com|photos\.app\.goo\.gl|dropbox(?:usercontent)?\.com|1drv\.ms|sharepoint\.com|onedrive\.live\.com|icloud\.com|wetransfer\.com|slack\.com/archives)/',
         'link to a work session or chat': r'(?i)https?://[^\s"\'<>]*[/_=?&-](?:sessions?|chats?|conversations?|threads?|c|share)(?:_?id)?[/_=](?=[\w-]*\d)[\w-]{12,}'}
TALK, WHO = 'link to a work session or chat', 'name of an assistant'
SURE = {'email': MAIL + r'(?:com|org|net|edu|gov|info|dev)\b',                                                        # the same for binary files: gigabytes of noise spell short endings and short keys by chance
        'key': r'\b(?:[rs]k[-_]|hf_|npm_|gh[pousr]_|github_pat_|glpat-)[A-Za-z0-9_-]{32,}|hooks\.slack\.com/(?:services|workflows)/\w|[?&;~](?:sig|Signature|hmac|X-Amz-Signature|X-Goog-Signature)=[A-Za-z0-9%/+_-]{40,}|\bAKIA[0-9A-Z]{16}\b|\bAIza[0-9A-Za-z_-]{35}\b|-----BEGI[N] '}
NAMES = {'c857d09d', 'c70eca6b', '7d3194f7', '60965168', '57de4cf4', '3ea125d0'}                                       # names of assistants, as the first letters of their sha256, so that this file holds none
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEVER = {'56b6b7a8': 'holds building outlines that the film must not publish'}                                        # files that must stay out, by the first letters of their sha256
LOOK = 'jpg jpeg png tif tiff webp gif bmp heic heif avif jp2 jxl psd svg exr hdr dds ktx blend glb gltf obj ply pdf mp4 mov m4v mkv webm avi wav mp3 flac ogg opus m4a aac aif aiff caf wma mid npy npz bin zip gz tgz bz2 xz zst tar 7z rar'.split()      # these count as pictures, sounds and archives even when they look like text. Every file that is not text counts anyway
VOICES = 'the voices never go into Git or onto GitHub. No film and no sound does, except score.wav and hall.wav'            # whatever the file is called and whatever SOURCES.csv says about it
SOUNDS = 'film/music/score.wav', 'film/music/voice/hall.wav'
PLAYS = 'mp4 m4v mov mkv webm avi mpg mpeg mts m2ts wmv flv 3gp ogv mxf wav w64 mp3 flac ogg oga opus m4a m4b mka aac aif aiff aifc caf wma amr ac3 au'.split()
PERSONAL = {0x013b: 'artist', 0x8298: 'copyright', 0x8825: 'place', 0x9c9d: 'author', 0xa430: 'owner of the camera', 0xa431: 'number of the camera', 0xa435: 'number of the lens', 0xc62f: 'number of the camera'}      # fields of a photo
XMP = rb'dc:creator|dc:rights|exif:GPS|photoshop:(City|AuthorsPosition)|(OwnerName|SerialNumber)\b'
PACKED = 'zip npz gz tgz bz2 xz zst tar 7z rar pdf'.split(); MOST = 1 << 30                                                # no single file inside a packed one is read beyond this size
WORDS = [w.lower() for w in os.environ.get('PRIVATE_WORDS', '').split('|') if w]

def fields(d, at=None):
    """Names of the personal fields in the EXIF block d. Some stand in a second list, and field 0x8769 says where that begins."""
    e = {b'II': '<', b'MM': '>'}.get(d[:2]); out = []
    try:
        first = at is None; at = struct.unpack(e + 'I', d[4:8])[0] if first else at
        for i in range(struct.unpack(e + 'H', d[at:at + 2])[0]):
            k, _, _, v = struct.unpack(e + 'HHII', d[at + 2 + 12 * i:at + 14 + 12 * i]); out += [PERSONAL[k]] if k in PERSONAL else fields(d, v) if k == 0x8769 and first else []
    except (TypeError, struct.error): pass
    return out

def blocks_of(b):
    """The parts of a picture or sound file that are not pixels or tones: [(kind, content)]."""
    out, i = [], 8
    if b[:4] == b'\x89PNG':
        while i + 12 <= len(b): n, k = struct.unpack('>I4s', b[i:i + 8]); out.append((k, b[i + 8:i + 8 + n] if k != b'IDAT' else b'')); i += 12 + n
    elif b[:2] == b'\xff\xd8':
        i = 2
        while i + 4 <= len(b) and b[i] == 255 and b[i + 1] != 0xda: n = struct.unpack('>H', b[i + 2:i + 4])[0]; out.append((b[i + 1], b[i + 4:i + 2 + n])); i += 2 + n
    elif b[:4] == b'RIFF':                                                   # WebP pictures, WAV sounds
        i = 12
        while i + 8 <= len(b): k, n = struct.unpack('<4sI', b[i:i + 8]); out.append((k, b[i + 8:i + 8 + n] if k in (b'EXIF', b'XMP ', b'LIST', b'bext', b'id3 ', b'ID3 ', b'iXML') else b'')); i += 8 + n + n % 2
    elif b[:4] == b'GIF8':
        table = lambda k: 6 << (b[k] & 7) if len(b) > k and b[k] & 128 else 0; i = 13 + table(10)
        while i + 1 < len(b) and b[i] in (0x21, 0x2c):
            k, d = b[i] == 0x21 and b[i + 1], b''; i += 2 if k is not False else 11 + table(i + 9)
            while i < len(b) and b[i]: d += b[i + 1:i + 1 + b[i]] if k in (0xfe, 0xff) else b''; i += 1 + b[i]
            i += 1; out.append((b'GIF comment' if k == 0xfe else b'GIF', d))
    elif b[:4] in (b'II*\0', b'MM\0*'): out.append((b'EXIF', b))
    elif b'Exif\0\0' in b[:1 << 20]: out.append((0xe1, b[b.index(b'Exif\0\0'):][:1 << 16]))
    return out

def inside(b):
    """What a picture, a sound or a table of numbers says besides its content: the kinds of personal data, and all its text."""
    kinds, text = [], b''
    if b[:6] == b'\x93NUMPY':                                                                                             # the head names the kind of table. Colours that follow it can look like a name of a kind by chance
        head = b[:10 + struct.unpack('<H', b[8:10])[0]] if b[6:7] == b'\1' else b[:12 + struct.unpack('<I', b[8:12].ljust(4, b'\0'))[0]]
        return [], b.replace(b'\0', b'') if re.search(rb"[<>|=][US]\d|[|]O", head) else b''                                  # words in a table take four bytes a letter; O is a table of anything
    for k, d in blocks_of(b):
        if k in (b'tEXt', b'zTXt', b'iTXt') and not d.startswith(b'Software\0'):
            kinds.append('text')
            for q in range(len(d) if len(d) < 300 or k != b'tEXt' else 0):                                                    # packed text begins somewhere after the title
                if d[q:q + 1] == b'\x78':
                    try: d += b'\n' + zlib.decompress(d[q:]); break
                    except zlib.error: pass
        elif k in (b'eXIf', b'EXIF') or (k == 0xe1 and d[:6] == b'Exif\0\0'): kinds += fields(d[6:] if d[:4] == b'Exif' else d)
        elif k in (0xe1, b'XMP ', b'GIF') and re.search(XMP, d): kinds.append('author or place')
        elif k == 0xed and b'8BIM\x04\x04' in d: kinds.append('caption or author')
        elif k in (b'GIF comment', b'bext', b'id3 ', b'ID3 ', b'iXML') and d.strip(b'\0 '): kinds.append('text')
        elif k == b'LIST' and d[:4] == b'INFO' and re.search(rb'(?:IART|ICMT|ICOP|INAM|IENG|ISBJ|ITCH|IKEY)', d): kinds.append('artist or comment')
        elif k not in (0xfe, 0xe1, 0xed, b'tEXt', b'zTXt', b'iTXt', b'XMP ', b'LIST', b'GIF'): continue
        text += (d if d is not b else b'') + b'\n'
    if not kinds and (i := b.find(b'<x:xmpmeta')) >= 0 and re.search(XMP, b[i:i + (1 << 20)]): kinds.append('author or place')            # the same block in any other kind of file
    return list(dict.fromkeys(kinds)), text

def plays(name, b):
    """Whether this is a sound or a film: by its ending, or by its first bytes when the ending says something else."""
    return name.lower().rsplit('.', 1)[-1] in PLAYS or (b[:4] in (b'RIFF', b'RF64') and b[8:12] in (b'WAVE', b'AVI ')) or b[:5] in (b'fLaC\0', b'OggS\0', b'caff\0') or b[:4] == b'\x1aE\xdf\xa3' or (b[:3] == b'ID3' and b[3:4] in (b'\2', b'\3', b'\4')) or (b[:4] == b'FORM' and b[8:11] == b'AIF') \
        or (b[4:8] == b'ftyp' and b[8:12] not in (b'avif', b'avis', b'heic', b'heix', b'mif1', b'msf1', b'jp2 ', b'jpx ')) or (len(b) > 3 and b[0] == 255 and b[1] & 0xe6 == 0xe2 and b[2] >> 4 not in (0, 15) and b[2] & 12 != 12)

def opened(b):
    """The files packed inside b, one after the other: (name, content). ValueError: this is packed, and cannot be opened here. No packed file: nothing."""
    try:
        if b[:4] in (b'PK\3\4', b'PK\5\6'):
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                if z.comment: yield 'comment', z.comment
                for i in z.infolist():
                    if i.file_size > MOST: raise ValueError
                    yield i.filename, z.read(i)
        elif b[:2] == b'\x1f\x8b' or b[:3] == b'BZh' or b[:6] == b'\xfd7zXZ\0':
            with {b'\x1f': gzip, b'B': bz2, b'\xfd': lzma}[b[:1]].open(io.BytesIO(b)) as z: c = z.read(MOST + 1)
            if len(c) > MOST: raise ValueError
            yield (b[10:].split(b'\0')[0].decode('latin1') if b[:1] == b'\x1f' and b[3] & 12 == 8 else '') or 'content', c              # a gz file may hold the name that its content had
        elif b[257:262] == b'ustar':
            with tarfile.open(fileobj=io.BytesIO(b), mode='r:') as z:
                for i in z:
                    if i.size > MOST: raise ValueError
                    yield i.name, ' '.join((i.linkname, i.uname, i.gname)).encode() if not i.isfile() else z.extractfile(i).read()
                    if i.isfile() and i.uname + i.gname: yield i.name + ', its owner', ' '.join((i.uname, i.gname)).encode()
        elif b[:4] in (b'(\xb5/\xfd', b'Rar!', b'%PDF', b'\x04"M\x18') or b[:6] == b"7z\xbc\xaf'\x1c": raise ValueError
    except (OSError, EOFError, RuntimeError, NotImplementedError, struct.error, zlib.error, lzma.LZMAError, zipfile.BadZipFile, tarfile.TarError): raise ValueError                   # damaged, or locked with a password

def packed(name, b, deep=0):
    """What the files inside a packed file break: [(rule, file inside)]. And how many were read, or None if not all of them could be."""
    out, n, all_read = [], 0, True
    try:
        for q, c in opened(b):
            n += 1; q = re.sub('[^ -~]', '?', q)[-90:]; h = hashlib.sha256(c).hexdigest()[:8]
            out += [(w, q) for w in faults(q, c) + ([VOICES] if plays(q, c) else []) + ([NEVER[h]] if h in NEVER else [])]
            more, k = packed(q, c, deep + 1) if deep < 4 else ([], None); out += [(w, q + ', ' + f) for w, f in more]; all_read &= k is not None
    except ValueError: all_read = False
    return out, n if all_read and (n or name.lower().rsplit('.', 1)[-1] not in PACKED) else None

def notes(t):
    """Only the texts and remarks of a Python program: elsewhere an @ multiplies."""
    try: return '\n'.join(q.string for q in tokenize.generate_tokens(io.StringIO(t).readline) if q.type in (tokenize.STRING, tokenize.COMMENT, getattr(tokenize, 'FSTRING_MIDDLE', -1)))
    except (SyntaxError, tokenize.TokenError): return t

def assistants(t): return any(hashlib.sha256(w.encode()).hexdigest()[:8] in NAMES for w in set(re.findall('[a-z]+', t.lower())) | {w.lower() for w in re.findall('[A-Z]?[a-z]+', t)})
def noise(b): return b'\0' in b or len(b[:1 << 16].decode('utf8', 'ignore').encode()) < .95 * len(b[:1 << 16])           # pictures and numbers, not text

def faults(name, b, binary=None):
    """The rules that the content b of a file breaks. Of a very large file give one stretch after the other, and say whether it is binary."""
    if b[:2] in (b'\xff\xfe', b'\xfe\xff') and binary is None: b = b.decode('utf-16', 'ignore').encode()
    binary = noise(b) if binary is None else binary; kinds, own = inside(b) if binary else ([], b''); out = ['personal data inside the picture (%s)' % ', '.join(kinds)] if kinds else []
    runs = lambda n, d: b'\n'.join(re.findall(rb'[ -~]{%d,}' % n, d)).decode(); t = b.decode('utf8', 'ignore') if not binary else runs(12, b) + '\n' + runs(4, own) + '\n' + runs(4, own.replace(b'\0', b''))
    real = lambda v: not binary or all(sum(abs(ord(p) - ord(q)) for p, q in zip(v, v[n:])) > slow * (len(v) - n) for n, slow in ((1, 6), (3, 1), (4, 1)))      # a picture can spell a key by chance, but there the letters change slowly (gray), or one colour comes again and again, every third or fourth letter the same. A key does neither
    for k, r in RULES.items():
        if any(k != 'key' or real(m[0]) for m in re.finditer(SURE.get(k, r) if binary else r, notes(t) if k == 'email' and name.endswith('.py') else t)): out.append(k)
    if binary and 'email' not in out and re.search(RULES['email'], runs(4, own)): out.append('email')
    if assistants(name + ' ' + t): out.append(WHO)
    low, raw = (t + ' ' + name).lower(), b.lower() if binary else b''
    if any(w in low or (len(w.encode()) > 5 and (w.encode() in raw or w.encode('utf-16-le') in raw or w.encode('latin1', 'replace') in own.lower())) for w in WORDS): out.append('private word')      # a short word turns up in noise by chance, so in a binary file it counts only inside text
    return out

@functools.lru_cache(None)
def lines():
    """Patterns of the files that have a line in film/assets/SOURCES.csv, for example cosmos/data/night_L*.npy or {mars,moon}.bin or tree_1..9.png. A later name in the same line may leave out the folder."""
    out = set()
    for r in csv.reader(open(ROOT + '/film/assets/SOURCES.csv')):
        for w in re.findall(r'(?:\{[^}]*\}|[^\s,{}])+', r[0]) if r else []:
            for q in [os.path.normpath(d + w) for d in ('film/', 'film/assets/')] if '/' in w else [w] if '.' in w and w[0] != '*' else []:
                p = re.sub(r'\\\{(.*?)\\\}', lambda m: '(' + m[1].replace(',', '|') + ')', re.escape(q)).replace(r'\*', r'[\w.-]*'); out.add(re.sub(r'\d+\\\.\\\.[A-Za-z]*\d+', r'\\d+', p))
    return re.compile('|'.join(sorted(out)))
def number(f): return next((r[5].strip() for r in csv.reader(open(ROOT + '/film/assets/SOURCES.csv')) if len(r) > 5 and 'film/' + r[0] == f), '')      # the sha256 that SOURCES.csv gives for a file
def credited(f): return bool(lines().fullmatch(f) or lines().fullmatch(os.path.basename(f)))

def git(*a):
    r = subprocess.run(['git', '-c', 'core.quotepath=off', *a], capture_output=True)
    return r.stdout if r.returncode == 0 else sys.exit('Git does not answer: %s Is this folder a Git checkout yet? Otherwise "git init" and "git add -A" come first.' % r.stderr.decode())
def main():
    os.chdir(ROOT); found, seen, look, talk, total = [], set(), set(), [], 0
    def say(what, f):
        if (what, f) not in found: found.append((what, f)); print('PROBLEM', what + ':', f)
    def one(f, b, when=''):
        s = f + when; seen.add((f, hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest())); text = not noise(b)
        for w in faults(f, b): say(w, s)
        if len(b) > 90e6: say('too large for Git', s)
        if b[:4] == b'\x7fELF': say('a compiled program', s)
        kind = not text or f.lower().rsplit('.', 1)[-1] in LOOK
        if (plays(f, b) and f not in SOUNDS) or f.lower().startswith('film/music/voice/original/'): say(VOICES, s)
        elif f in SOUNDS and 'earlier' not in when and number(f) not in ('', hashlib.sha256(b).hexdigest()): say('not the sound that was checked. Listen to it, no voice may be in it, then write its new sha256 into film/assets/SOURCES.csv', s)
        elif (n := hashlib.sha256(b).hexdigest()[:8]) in NEVER: say(NEVER[n], s)
        elif (kind or re.match(r'film/.*/data(/|_)', f)) and not f.endswith('.csv') and not credited(f): say('no line in film/assets/SOURCES.csv', s)
        if text and f.endswith(('.md', '.html')) and re.search('[\u2013\u2014]', b.decode('utf8', 'ignore')): say('long dash', s)
        bad, n = packed(f, b)
        for w, q in bad: say(w, '%s, inside it %s' % (s, q))
        if kind: look.add(s + (' (listen to it: no voice may be in it)' if f in SOUNDS else ' (packed, not opened)' if n is None and not bad else ' (packed, not all of it could be opened)' if n is None else ' (packed, files inside: %d, all read)' % n if n else ''))
    here = [f for f in dict.fromkeys(git('ls-files', '-z', '-co', '--exclude-standard').decode().split('\0')) if f and os.path.isfile(f)]
    for f in here: b = open(f, 'rb').read(); total += len(b); one(f, b)
    refs = ['--branches', '--tags'] + (['HEAD'] if subprocess.run(['git', 'rev-parse', '-q', '--verify', 'HEAD'], capture_output=True).returncode == 0 else [])
    staged = [(m[2].decode(), m[1].decode()) for m in re.finditer(rb'(?:100\d{3}|120000) ([0-9a-f]+) \d\t([^\0]+)\0', git('ls-files', '-s', '-z'))]
    past = [(m[2].decode(), m[1].decode()) for m in re.finditer(rb':\d{6} (?:100\d{3}|120000) [0-9a-f]+ ([0-9a-f]+) [A-Z]\d*\0([^\0]+)\0', git('log', *refs, '--format=', '--raw', '--no-abbrev', '--no-renames', '-m', '-z'))]
    with subprocess.Popen(['git', 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as cat:                # one content after the other
        for rows, when in (staged, ' (staged, and not the file you see in the folder)'), (past, ' (in an earlier commit)'):
            for f, h in dict.fromkeys(rows):
                if (f, h) in seen: continue
                cat.stdin.write(h.encode() + b'\n'); cat.stdin.flush(); n = int(cat.stdout.readline().split()[2]); one(f, cat.stdout.read(n + 1)[:n], when)
    commits = [c.strip('\n').split('\0') for c in git('log', *refs, '--format=%h%x00%an%x00%ae%x00%cn%x00%ce%x00%B%x01').decode('utf8', 'ignore').split('\1') if c.strip()]; people = collections.defaultdict(list)
    def words(t, who):
        """The text of a commit or tag. A link to a session and the name of an assistant are for a person to judge there, everything else is a problem."""
        for w in faults('', t.encode()): talk.append('%s holds a %s' % (who, w)) if w == TALK else talk.append('%s names an assistant' % who) if w == WHO else say(w, who)
    for h, an, ae, cn, ce, text in commits:
        people[an, ae].append('the author of commit ' + h); people[cn, ce].append('the committer of commit ' + h); words(text, 'the text of commit ' + h)
    if not os.environ.get('CI'):                                # the name that the next commit would carry
        for v in 'GIT_AUTHOR_IDENT', 'GIT_COMMITTER_IDENT':
            if m := re.match(r'(.*) <(.*)> \d+ ', subprocess.run(['git', 'var', v], capture_output=True, text=True).stdout): people[m[1], m[2]].append('the next commit (git config user.name and user.email)')
    for q in git('for-each-ref', '--format=%(refname)%00%(objecttype)%00%(taggername)%00%(taggeremail)%00%(contents)%01', 'refs/heads', 'refs/tags').decode('utf8', 'ignore').split('\1'):
        ref, kind, n, a, text = (q.strip('\n').split('\0') + [''] * 4)[:5]
        for w in faults(ref, b''): talk.append('the name of %s holds the name of an assistant' % ref) if w == WHO else say(w, ref if w != 'private word' else 'the name of a branch or tag')
        if kind == 'tag': people[n, a.strip('<>')].append('the maker of the tag ' + ref); words(text, 'the text of the tag ' + ref)
    names = []
    for (n, a), who in people.items():
        who = list(dict.fromkeys(who)); names.append('"%s": %s%s' % (n, ', '.join(who[:4]), ' and %d more' % (len(who) - 4) if len(who) > 4 else ''))
        if assistants(n + ' ' + a): talk += ['%s carries the name of an assistant' % w for w in who]
        for w in who[:1]:
            if not re.search(r'(^|[@.+-])no-?reply[@.]', a): say('an address that is not a noreply address', w)
            if any(q in (n + ' ' + a).lower() for q in WORDS): say('private word', w)
    talk = list(dict.fromkeys(talk))
    for title, rows in ('In the commits, branches and tags: assistants and work sessions. After a push everyone can read this for good', talk), ('Names that the commits carry', names), ('Files that are not text', sorted(look)):
        if rows: print('\nFOR A PERSON TO LOOK AT. %s:' % title); [print('  ' + r) for r in rows]
    print('\n%d files, %.1f MB, %d commits: %d problems, and %d things for a person to look at (%d about assistants or sessions in commits, branches and tags, %d names, %d files)%s' % (len(here), total / 1e6, len(commits), len(found), len(talk) + len(names) + len(look), len(talk), len(names), len(look), '' if WORDS else '. No PRIVATE_WORDS given, so names were not looked for')); sys.exit(bool(found))
if __name__ == '__main__': main()
