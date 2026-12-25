"""Fast reader for the uncompressed multilayer files Blender writes (single or multi part)."""
import struct
import numpy as np
def read(fn):
    d = open(fn, 'rb').read(); fl = struct.unpack_from('<I', d, 4)[0]; multi = bool(fl & 0x1000); p = 8; parts = []; O = {}
    def s(p): e = d.index(b'\0', p); return d[p:e].decode(), e+1
    while True:
        Hh = {}
        while True:
            n, p = s(p)
            if not n: break
            _, p = s(p); z = struct.unpack_from('<i', d, p)[0]; Hh[n] = d[p+4:p+4+z]; p += 4+z
        if not Hh: break
        parts.append(Hh)
        if not multi: break
    tabs = []
    for Hh in parts:
        x0, y0, x1, y1 = struct.unpack('<4i', Hh['dataWindow']); w, h = x1-x0+1, y1-y0+1; tabs.append((w, h, struct.unpack_from('<%dQ' % h, d, p))); p += 8*h
    for Hh, (w, h, off) in zip(parts, tabs):
        ch = []; q = 0; cc = Hh['channels']; pre = (Hh['name'].decode()+'.') if 'name' in Hh else ''
        while cc[q]: e = cc.index(b'\0', q); ch.append((cc[q:e].decode(), struct.unpack_from('<i', cc, e+1)[0])); q = e+17
        bs = [2 if t == 1 else 4 for _, t in ch]; hd = 12 if multi else 8; ls = hd+w*sum(bs); off = np.array(off); assert Hh['compression'][0] == 0
        a = np.frombuffer(d, np.uint8, ls*h, int(off[0])).reshape(h, ls) if np.all(np.diff(off) == ls) else np.stack([np.frombuffer(d, np.uint8, ls, int(k)) for k in off]); o = hd
        for (n, t), b in zip(ch, bs): O[pre+n] = a[:, o:o+w*b].copy().view(np.float16 if t == 1 else np.float32).astype(np.float32); o += w*b
    return O
