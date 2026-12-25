"""Downloads the scans and fonts the church part uses into film/assets, from the direct addresses in data/assets.csv, and checks every sha256.
python fetch.py"""
import csv, hashlib, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.environ.get('ONE_PETAL_ROOT'); A = os.path.join(R, 'film', 'assets') if R and os.path.isdir(os.path.join(R, 'film')) else os.path.join(HERE, '..', 'assets')
digest = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def get(r):
    p = os.path.join(A, r['file'])
    if os.path.exists(p) and digest(p) == r['sha256']: return 0
    os.makedirs(os.path.dirname(p), exist_ok=True)
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(r['download'], headers={'User-Agent': 'Mozilla/5.0'}), timeout=300) as f: b = f.read()
            if hashlib.sha256(b).hexdigest() == r['sha256']: break
        except OSError as e:
            if k == 4: raise
    else: sys.exit('The file at the source is not the one this film was made with: '+r['download'])
    open(p+'.part', 'wb').write(b); os.replace(p+'.part', p); return len(b)
if __name__ == '__main__':
    rows = list(csv.DictReader(open(os.path.join(HERE, 'data', 'assets.csv'))))
    with ThreadPoolExecutor(6) as ex: n = sum(ex.map(get, rows))
    print('%d files ready, %.0f MB downloaded' % (len(rows), n/1e6))
