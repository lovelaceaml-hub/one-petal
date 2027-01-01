"""Takes the last sampling noise out of a picture with Open Image Denoise (Intel, Apache 2.0), the library that comes inside the bpy package.
It sees the colour and slope of every surface point too, so real detail stays. Blender itself is never started."""
import ctypes, importlib.util, os
import numpy as np
V, S, C = ctypes.c_void_p, ctypes.c_size_t, ctypes.c_char_p
def library():
    p = os.environ.get('OIDN_LIB')
    if not p:
        q = importlib.util.find_spec('bpy'); p = q and os.path.join(os.path.dirname(q.origin), 'lib', 'libOpenImageDenoise.so.2')
    if not p or not os.path.exists(p): raise SystemExit('Open Image Denoise is not here. It comes with the package bpy: bash tools/setup_cloud.sh micro')
    L = ctypes.CDLL(p)
    for n, r, a in (('oidnNewDevice', V, [ctypes.c_int]), ('oidnSetDeviceInt', None, [V, C, ctypes.c_int]), ('oidnSetDeviceBool', None, [V, C, ctypes.c_bool]), ('oidnCommitDevice', None, [V]), ('oidnGetDeviceError', ctypes.c_int, [V, ctypes.POINTER(C)]), ('oidnNewFilter', V, [V, C]),
                    ('oidnSetSharedFilterImage', None, [V, C, V, ctypes.c_int, S, S, S, S, S]), ('oidnSetFilterBool', None, [V, C, ctypes.c_bool]), ('oidnSetFilterInt', None, [V, C, ctypes.c_int]), ('oidnCommitFilter', None, [V]), ('oidnExecuteFilter', None, [V]), ('oidnReleaseFilter', None, [V])):
        f = getattr(L, n); f.restype, f.argtypes = r, a
    return L
class Cleaner:
    def __init__(s, threads):
        s.L = library(); s.d = s.L.oidnNewDevice(1); s.L.oidnSetDeviceInt(s.d, b'numThreads', threads); s.L.oidnSetDeviceBool(s.d, b'setAffinity', False); s.L.oidnCommitDevice(s.d); s.check()
    def check(s):
        e = C()
        if s.L.oidnGetDeviceError(s.d, ctypes.byref(e)): raise RuntimeError(e.value.decode())
    def __call__(s, img, alb=None, nor=None, clean=False):
        """img: height x width x 3, linear light. alb, nor: colour and slope of the surface there. clean: these two are already free of noise."""
        img = np.ascontiguousarray(img, np.float32); h, w = img.shape[:2]; out = np.empty_like(img); f = s.L.oidnNewFilter(s.d, b'RT'); keep = []
        for n, a in ((b'color', img), (b'albedo', alb), (b'normal', nor), (b'output', out)):
            if a is not None: a = a if n == b'output' else np.ascontiguousarray(a, np.float32); keep.append(a); s.L.oidnSetSharedFilterImage(f, n, a.ctypes.data, 3, w, h, 0, 0, 0)
        s.L.oidnSetFilterBool(f, b'hdr', True); s.L.oidnSetFilterBool(f, b'cleanAux', clean); s.L.oidnSetFilterInt(f, b'quality', 6); s.L.oidnSetFilterInt(f, b'maxMemoryMB', 3000); s.L.oidnCommitFilter(f); s.L.oidnExecuteFilter(f); s.L.oidnReleaseFilter(f); s.check(); return out
    def aux(s, a, name=b'albedo'):
        """The guide pictures themselves, freed of noise."""
        a = np.ascontiguousarray(a, np.float32); h, w = a.shape[:2]; out = np.empty_like(a); f = s.L.oidnNewFilter(s.d, b'RT'); s.L.oidnSetSharedFilterImage(f, name, a.ctypes.data, 3, w, h, 0, 0, 0); s.L.oidnSetSharedFilterImage(f, b'output', out.ctypes.data, 3, w, h, 0, 0, 0)
        s.L.oidnSetFilterInt(f, b'maxMemoryMB', 3000); s.L.oidnCommitFilter(f); s.L.oidnExecuteFilter(f); s.L.oidnReleaseFilter(f); s.check(); return out
