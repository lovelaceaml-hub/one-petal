"""Puts the universe data back together, if it is still in the 9 pieces in which it left the computer that made it.
python film/cosmos/join_pieces.py FOLDER_WITH_PIECES FOLDER_FOR_THE_RESULT
The pieces "One Petal universe data, piece N of 9.bin", one after the other, are five of the seven files cosmos-*.tar.zst. The other two were handed over whole. Every result is checked against cosmos.pack.json. Needs only Python."""
import glob, hashlib, json, os, re, sys
ORDER = ['cosmos-c1e645f81decff54.tar.zst', 'cosmos-0f3ea8ab914cf27a.tar.zst', 'cosmos-0fc1f0966dc4147c.tar.zst', 'cosmos-002d03007eb6daf8.tar.zst', 'cosmos-ff8b4a91cc55a55b.tar.zst']
def main(src, out):
    parts = {p['name']: p for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'cosmos.pack.json')))['parts']}
    fs = {int(re.search(r'piece (\d+) of 9', f)[1]): f for f in glob.glob(os.path.join(src, '*piece * of 9*.bin'))}; miss = [n for n in range(1, 10) if n not in fs]
    if miss: sys.exit('These pieces are missing: %s' % miss)
    os.makedirs(out, exist_ok=True); k = 1; f = open(fs[1], 'rb')
    for n in ORDER:
        left, h, p = parts[n]['size'], hashlib.sha256(), os.path.join(out, n)
        with open(p + '.part', 'wb') as o:
            while left:
                b = f.read(min(left, 1 << 22))
                if not b:
                    k += 1
                    if k > 9: sys.exit('The pieces are too short.')
                    f = open(fs[k], 'rb'); continue
                o.write(b); h.update(b); left -= len(b)
        if h.hexdigest() != parts[n]['sha256']: sys.exit('%s is not right. One piece is damaged or was saved twice.' % n)
        os.replace(p + '.part', p); print(n, 'right', flush=True)
if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(*sys.argv[1:])
