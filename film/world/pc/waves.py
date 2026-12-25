"""The sea surface: three tiling patches made from a real wind sea spectrum (Elfouhaily style slope, with directional spread), with slope, broken crests and height."""
from pcio import *
def patch(L, N, kmin, kmax, wind=9.5, seed=1, chop=1.15, foam=0.):
    g = 9.81; rng = np.random.default_rng(seed); k1 = np.fft.fftfreq(N, L/N)*2*np.pi; kx, ky = np.meshgrid(k1, k1); k = np.hypot(kx, ky); k[0, 0] = 1; Om = .84; k0 = g/wind**2; kp = k0*Om*Om; cp = np.sqrt(g/kp); c = np.sqrt(g/k*(1+(k/370)**2)); cm = .23; us = wind*np.sqrt(1e-3*(.8+.065*wind))
    Lpm = np.exp(-1.25*(kp/k)**2); Gm = np.exp(-(np.sqrt(k/kp)-1)**2/(2*.08**2)*.5); Bl = .5*.006*np.sqrt(Om)*cp/c*Lpm*1.7**Gm*np.exp(-Om/np.sqrt(10)*(np.sqrt(k/kp)-1)); am = .01*(1+(np.log(us/cm) if us < cm else 3*np.log(us/cm))); Bh = .5*am*cm/c*Lpm*np.exp(-.25*(k/370-1)**2); S = (Bl+Bh)/k**3
    D = np.tanh(.173+4*(c/cp)**2.5+.13*us/cm*(cm/c)**2.5); ph = np.arctan2(ky, kx)-.35; Y = np.maximum(1+D*np.cos(2*ph), 0)/(2*np.pi); w = 1/(1+np.exp(-(np.log(k/kmin))*9))*(1/(1+np.exp((np.log(k/kmax))*9))); P = S/k*Y*w; P[0, 0] = 0; dk = 2*np.pi/L
    h = (rng.normal(size=(N, N))+1j*rng.normal(size=(N, N)))*np.sqrt(P/2)*dk*N*N*1.0; F = lambda a: np.real(np.fft.ifft2(a))*np.sqrt(2); H = F(h); sx, sy = F(1j*kx*h), F(1j*ky*h); jx, jy, jc = F(kx*kx/k*h)*chop, F(ky*ky/k*h)*chop, F(kx*ky/k*h)*chop; J = (1-jx)*(1-jy)-jc*jc; o = np.zeros((N, N, 4), np.float32); o[..., 0] = sx; o[..., 1] = sy; o[..., 3] = H
    if foam:                                                               # crests that fold over break; the foam trails behind them down the wind
        q = np.quantile(J, foam); f = np.clip((q-J)/max(q-J.min(), 1e-6)*3.2, 0, 1); t = f.copy()
        for i in range(1, 26): t = np.maximum(t, np.roll(f, (int(i*.34), i), (0, 1))*np.exp(-i/9.)*.6)
        o[..., 2] = t
    return o
def build(S):
    for i, (L, N, a, b, fo) in enumerate(((2911., 1024, .008, .45, 0.), (331., 1024, .45, 5.2, .010), (23.7, 1024, 5.2, 90., 0.))): S.line('waves', S.arr(patch(L, N, a, b, seed=5+i, foam=fo), 'wave%d' % i), L)
if __name__ == '__main__':
    for L, N, a, b in ((2911., 1024, .008, .45), (331., 1024, .45, 5.2), (23.7, 1024, 5.2, 90.)): o = patch(L, N, a, b, foam=.01); print(L, 'height rms %.2f slope rms %.3f foam %.4f' % (o[..., 3].std(), np.hypot(o[..., 0], o[..., 1]).std(), o[..., 2].mean()))
