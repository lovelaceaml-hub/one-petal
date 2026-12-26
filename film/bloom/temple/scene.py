"""Connects the parts to the section "bloom" and finishes the pictures of its last stretch: air, cloud, motion blur, film."""
import bpy, math, os, time, numpy as np
from mathutils import Matrix


class _Still:                                                        # stands in for the haze value of the simple version: the air is now laid over the finished light, see air()
    default_value = 0.


LAWN = (1.35, 1.24, 1.25), (3.2, 3.1, .3)       # real grass against the flat tone, close by and the rise toward the far edge, where one sees the bright tips; measured on frame 305 made both ways

def attach(B):
    import house, land, yard, plants, cloud
    import post, spec, film as FL, shot as SH
    B.FAR_TREES = ((58., -48., 1.7, .80), (76., -52., 3.6, .86))        # the other cherries stand on the verge of the street, not inside the house
    B.haze = lambda m: _Still()
    first = B.Section.frame

    def temple(s, col):
        T_ = Matrix.Translation((-B.P0).tolist()); bl = bpy.data.collections.new('bld'); col.children.link(bl); t = time.time()
        def said(w): print('%s %.1f s' % (w, time.time() - t), flush=True)
        r = np.random.default_rng(21); M = house.build(bl); said('house'); yard.materials(M); yard.build(bl, M, r); said('site'); land.ground(bl); land.streets(bl); said('ground'); print(land.city(bl, np.random.default_rng(22)), 'buildings near, middle, far'); said('city')
        if s.z: print(land.woods(bl, plants.materials(), np.random.default_rng(23), B, s.need_z), 'trees'); said('woods')
        for o in bl.objects: o.matrix_world = T_ @ o.matrix_world
        s.sc.cycles.sample_clamp_direct = 12
        if s.z == 1: lawn_like_grass()
        s.sky_ring = ring()

    def lawn_like_grass():
        """Up to frame 305 the blurred lawn is one flat tone, from 306 on it is real grass, a little lighter. The tone goes there slowly, so that nothing jumps at the join."""
        nt = bpy.data.materials['blurred_lawn'].node_tree; N, C = nt.nodes.new, nt.links.new; l = next(q for q in nt.links if q.to_socket.name == 'Base Color'); src, to = l.from_socket, l.to_socket
        g, x, r = N('ShaderNodeNewGeometry'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; C(g.outputs['Position'], x.inputs[0]); C(x.outputs[1], r.inputs[0]); r.inputs[1].default_value, r.inputs[2].default_value = 11.9, 13.5
        a, m = N('ShaderNodeVectorMath'), N('ShaderNodeVectorMath'); a.operation = 'MULTIPLY_ADD'; m.operation = 'MULTIPLY'; C(r.outputs[0], a.inputs[0]); C(a.outputs[0], m.inputs[1]); C(src, m.inputs[0]); C(m.outputs[0], to)
        for f, near, more in ((262, (1, 1, 1), (0, 0, 0)), (B.Z2 - 1, *LAWN)):
            for i, v in ((1, more), (2, near)): a.inputs[i].default_value = v; a.inputs[i].keyframe_insert('default_value', frame=f)

    def ring():
        """Colour of the sky just over the horizon for every compass direction, from the same photograph that lights the scene."""
        im = bpy.data.images.load(B.sky_file('2k'), check_existing=True); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[int(h * .512):int(h * .535), :, :3].mean(0)
        from scipy.ndimage import gaussian_filter1d; return np.stack([gaussian_filter1d(a[:, k], w / 40, mode='wrap') for k in range(3)], 1) * B.SKY_E

    def rays(p, U3, H, W, tx, ty, rows):
        R, U, F = U3; a = ((np.arange(W) + .5) / W * 2 - 1) * tx; b = (1 - (np.arange(H)[rows] + .5) / H * 2) * ty; d = F + a[None, :, None] * R + b[:, None, None] * U; return d / np.linalg.norm(d, axis=2, keepdims=True)

    def air(s, img, dist, p, U3, tx, ty, t):
        """Morning haze: thickest in the valley, half as thick 260 m higher. Exact along each ray."""
        from scipy.ndimage import median_filter, minimum_filter, uniform_filter, zoom
        H, W = dist.shape; hs = 380.; L0 = 6800. - 1500. * float(spec.smooth(t, 19.8, 21.4)); n = len(s.sky_ring); T = np.empty((H, W), np.float32)
        for q in range(0, H, 128):
            rows = slice(q, q + 128); d = rays(p, U3, H, W, tx, ty, rows); D = dist[rows]; k = d[..., 2] / hs; kd = np.clip(k * D, -30, 30); od = math.exp(-max(p[2], 0) / hs) / L0 * np.where(np.abs(kd) < 1e-3, D, -np.expm1(-kd) / np.where(np.abs(k) < 1e-9, 1e-9, k)); T[rows] = np.where(dist[rows] > 80000, 1., np.exp(-np.clip(od, 0, 20)))            # the photograph of the sky already holds its own haze
        if T.min() < .95: # with the shutter open the distance at a moving edge is one chance sample: far edges take the middle value around them, near branches keep their own
            b = max(1, W // 960); h_, w_ = H // b * b, W // b * b; q_ = np.sort(T[:h_, :w_].reshape(H // b, b, W // b, b).transpose(0, 2, 1, 3).reshape(H // b, W // b, b * b), 2); c_ = (q_ < .9999).sum(2); L = np.where(c_ > 0, np.take_along_axis(q_, np.maximum(c_ - 1, 0)[..., None] // 2, 2)[..., 0], 1.); L = np.where(c_ == 0, minimum_filter(L, 17), L); m = median_filter(L, 7);           # sky close to a ridge takes the air of the ridge, so the ridge fades evenly up to its edge
            m = uniform_filter(m, 5); m = np.pad(zoom(m, b, order=1, mode='nearest', grid_mode=True), ((0, H - h_), (0, W - w_)), 'edge'); v = np.abs(T - uniform_filter(T, 3 * b)) > .018; e = np.clip(uniform_filter(v.astype(np.float32), 7 * b) * 4, 0, 1); T = T * (1 - e) + m * e
        for q in range(0, H, 128):
            rows = slice(q, q + 128); d = rays(p, U3, H, W, tx, ty, rows); u = (.5 - (np.arctan2(d[..., 1], d[..., 0]) + B.HDRI_ROT) / (2 * math.pi)) % 1. * n; i = u.astype(int) % n; f = (u - np.floor(u))[..., None]; c = s.sky_ring[i] * (1 - f) + s.sky_ring[(i + 1) % n] * f; x = T[rows][..., None]; img[rows] = img[rows] * x + (c * .97).astype(np.float32) * (1 - x)
        return img

    def grab(sh):
        """Like the shared one, but with the plain depth of the first surface: the averaged distance is grainy behind glass."""
        sh.sc.render.filepath = sh.tmp; bpy.ops.render.render(write_still=True); fn = sh.tmp if os.path.exists(sh.tmp) else sh.tmp + '.exr'; e = post.read_exr(fn); os.remove(fn); g = lambda *n: next(v for k, v in e.items() if k.endswith(n))
        o = np.stack([g('Combined.R'), g('Combined.G'), g('Combined.B'), g('Combined.A'), np.minimum(g('Depth.Z', 'Depth.V'), 9e4) / sh.mist], -1); q = o[..., :3]; q[:2] = q[2]; q[-2:] = q[-3]; q[:, :2] = q[:, 2:3]; q[:, -2:] = q[:, -3:-2]; return o

    def frame(s, f):
        t = f / 24
        if B.zone(f) < 2 or t >= B.WH1: return first(s, f)
        if B.zone(f) != s.z: s.start(B.zone(f))
        s.sc.view_layers[0].use_pass_z = True; s.shoot.grab = lambda: grab(s.shoot); a = s.a; sh = getattr(a, 'shutter', .5); s.sc.render.use_motion_blur = sh > 0;
        if not a.spp and getattr(a, 'quality', 'final') == 'final': s.sc.cycles.samples = int(round(14 + 2 * float(spec.smooth(t, 14.9, 15.9))))      # thin leaves far away need more than petals close by
        s.live['petal0'].hide_render = t >= B.GV.HAND1 - 1e-6
        img, dist, _ = s.shoot.shoot(f); img = np.minimum(img.astype(np.float32), 24.); dist = dist.astype(np.float32); p, R, U, Fv, hf, foc, ap = B.pose(t); tx = math.tan(math.radians(hf) / 2); ty = tx * s.H / s.W; H, W = dist.shape; crop = getattr(a, 'crop', None)
        if crop: x, y, w, h = crop; Fv = Fv + R * ((2 * x + w - 1) * tx) + U * ((1 - 2 * y - h) * ty); tx *= w; ty *= h          # a crop is a smaller window in the same view
        img = air(s, img, dist, p, (R, U, Fv), tx, ty, t); cl = post.lin(spec.C['cloud'])
        if t > 14.:                                                     # from the first frame that shows the sky of the west, so no cloud can appear from nowhere
            ends = None
            if sh > 0 and not crop:
                k = s.H / s.W; ends = [(*q[:4], math.tan(math.radians(q[4]) / 2), math.tan(math.radians(q[4]) / 2) * k) for q in (B.pose(t - sh / 48), B.pose(t + sh / 48))]
            from scipy.ndimage import median_filter
            m = median_filter(dist, 5); dist = np.where((m > 400) & (dist > 2.5 * m), m, dist)          # a chance sample of sky or far ground between far treetops must not open a hole for the cloud
            img = cloud.over(img, dist, (p, R, U, Fv, tx, ty), post.SUN, np.asarray(join(cl, t)), ends, s.sky_ring[int((.5 - (math.atan2(Fv[1], Fv[0]) + B.HDRI_ROT) / (2 * math.pi)) % 1. * len(s.sky_ring)) % len(s.sky_ring)] * .97)          # far cloud melts into the true colour of the horizon
        img = SH.halation(img, s.W, .018); wh = float(spec.smooth(t, B.WH0, B.WH1)); out = np.empty(img.shape, np.uint8)
        for q in range(0, len(img), 240): out[q:q + 240] = SH.to8(post.lin(FL.film(img[q:q + 240], B.ev(t)) * np.float32(255)) * (1 - wh) + cl * wh, f * 4096 + q)
        return out

    def join(cl, t): # the scene light that the film turns into the colour both sides of the join share
        k = round(B.ev(t), 4)
        if k not in _J: _J[k] = FL.solve(spec.C['cloud'], k)
        return _J[k]
    _J = {}
    B.Section.temple = temple; B.Section.frame = frame
