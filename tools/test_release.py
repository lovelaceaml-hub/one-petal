"""The blossom casts a shadow before the separate petal layer exists.
Run with the bloom packages installed, before building any scene data."""
from pathlib import Path
import sys
import math
import numpy as np

film = Path(__file__).resolve().parents[1] / 'film'
sys.path[:0] = [str(film / 'bloom'), str(film)]
import bpy
from mathutils import Matrix
import bloom, flight, near, spec, grove, shot


def check():
    first = int(flight.STIR * spec.FPS) - 1
    assert flight.track.place(first / spec.FPS) is None
    # Also check times inside the shutter and the first fully free pose.
    for f in np.arange(first, 307, .25):
        t = f / spec.FPS
        cam = bloom.lens(f)
        a, M = flight.world(t, cam)
        assert np.isfinite(a).all() and np.isfinite(M).all()
        p, right, up, front, hf = cam
        axes = np.stack([right, up, -front], axis=1)
        assert np.allclose(M, axes @ np.array(flight.orient(t).to_matrix()))
        if t < flight.T0:
            assert np.array_equal(a, np.zeros(3))
        if t <= flight.RISE[0]:
            # The petal slides along the flower, independent of the lens.
            other, _ = flight.world(t, (p + front, *cam[1:]))
            assert np.array_equal(a, other)
        if t >= flight.T0:
            # The old projection exists from release on and must not change.
            tip = np.cos(flight.TIP) * near.RT + np.sin(flight.TIP) * near.UP
            held = (tip * .0056 + near.NN * .0011) * spec.smooth(t, *flight.SLIDE)
            free = p + axes @ flight.view(t, hf)
            k = spec.smooth(t, *flight.RISE)
            assert np.allclose(a, held * (1 - k) + free * k, rtol=0, atol=1e-10)
    print('Checked the attached shadow, slide, release and free flight.')


def check_interpolation(owner):
    modes = {key.interpolation for layer in owner.animation_data.action.layers
             for strip in layer.strips for bag in strip.channelbags
             for curve in bag.fcurves for key in curve.keyframe_points}
    assert modes == {"LINEAR"}, (owner.name, modes)


def check_shutter():
    scene = bpy.context.scene
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    co = shot.camera(scene)
    co.rotation_mode = 'QUATERNION'
    cam = co.data
    n = 18
    mesh = bpy.data.meshes.new('test_mesh')
    mesh.from_pydata((flight.forms(n)[0]['V'] * 1e-3).tolist(), [], [])
    petal = shot.link(scene.collection, mesh)
    petal['n'] = n
    petal.rotation_mode = 'QUATERNION'
    leaf = bpy.data.objects.new('test_leaf', None)
    scene.collection.objects.link(leaf)
    falling = grove.Falling.__new__(grove.Falling)
    falling.P = [dict(o=leaf, p=np.array([1., 2., 1.]), t=12.7,
                      v=np.array([.4, .1, -.6]), a=.10, w=5., sp=3.,
                      ph=np.arange(4.), ax=np.array([0., 0., 1.]))]

    def setup(first, last):
        co.animation_data_clear()
        cam.animation_data_clear()
        leaf.animation_data_clear()
        keys = range(first - 1, last + 2)
        previous = None
        for f in keys:
            p, r, up, forward, hf = bloom.lens(f)
            q = Matrix(np.stack([r, up, -forward], 1).tolist()).to_quaternion()
            if previous is not None and q.dot(previous) < 0:
                q.negate()
            previous = q
            co.location = p
            co.rotation_quaternion = q
            cam.lens = 18 / math.tan(math.radians(hf) / 2)
            cam.dof.focus_distance = bloom.pose(f / 24)[5]
            co.keyframe_insert('location', frame=f)
            co.keyframe_insert('rotation_quaternion', frame=f)
            cam.keyframe_insert('lens', frame=f)
            cam.dof.keyframe_insert('focus_distance', frame=f)
        shot.linear(co, cam)
        flight.key(petal, keys, bloom.lens)
        falling.keys(range(first, last + 1), lambda f: bloom.lens(f)[0])
        for owner in (co, cam, petal, mesh.shape_keys, leaf):
            check_interpolation(owner)

    def sample(f):
        scene.frame_set(math.floor(f), subframe=f - math.floor(f))
        m = np.linalg.inv(np.array(co.matrix_world)) @ np.array(petal.matrix_world)
        v = m[:3, 3]
        assert v[2] < 0 and np.isfinite(m).all()
        xy = v[:2] * np.array([1., -1.]) * (3840 * cam.lens / 36 / -v[2])
        blocks = mesh.shape_keys.key_blocks[1:]
        weights = {int(b.name): b.value for b in blocks if b.value > 0}
        assert abs(sum(weights.values()) - 1) < 1e-6
        for frame, value in weights.items():
            assert abs(value - max(0., 1 - abs(frame - f))) < 1e-6
        return np.r_[xy, m.ravel(), cam.dof.focus_distance, np.array(leaf.matrix_world).ravel()]

    frames = (258, 269, 270, 271, 274, 275, 282, 294, 305)
    offsets = (-.25, 0., .25)
    setup(258, 305)
    expected = {f + k: sample(f + k) for f in frames for k in offsets}
    peak = 0.
    for f in frames:
        setup(f, f)
        for k in offsets:
            actual = sample(f + k)
            reference = expected[f + k]
            peak = max(peak, np.linalg.norm(actual[:2] - reference[:2]))
            np.testing.assert_allclose(actual, reference, rtol=0., atol=1.e-6)
    print(f"{len(expected)} shutter samples agreed across batches. Maximum center difference was {peak:.8f} pixels.")


def check_surface():
    """The visible surface wraps at the claw. Keep the old contact and attachment samples."""
    F, motion = flight.F, flight.PM
    shape = F.shape(0)
    hero = F.Form(0, hero=True)
    y = np.linspace(0., shape.cy, 1800)
    x = np.full_like(y, 1.e-7)
    assert np.max(np.abs(hero.small(x, y, shape) - hero.small(-x, y, shape))) < 1.e-5
    theta = np.linspace(-math.pi, math.pi, 721)
    z = hero.small(np.sin(theta)*1.e-7, shape.cy + np.cos(theta)*1.e-7, shape)
    assert np.ptp(z) < 1.e-5
    # Check close pairs across the angular cut and the center of the ripple.
    points = np.array([[-7.55, -1.e-8, .1], [-7.55, 1.e-8, .1],
                       [-7., -1.e-8, .1], [-7., 1.e-8, .1],
                       [-5., .2, .3], [3., .5, .5]])
    for f in (270, 282, 294, 305, 530, 672, 818, 1070, 1186, 1270):
        t = f / spec.FPS
        v = flight.skin(points, t)
        np.testing.assert_allclose(v[:4:2], v[1:4:2], atol=1.e-6, rtol=0)
        assert np.array_equal(v[4:], motion.bend(points, t)[4:])
    for n in (18, 70):
        first, last = [q['V'] for q in flight.forms(n, reference=True)]
        mask = first[:, 0] < first[:, 0].min() + .7
        a, b = flight.attachment(n)
        assert np.array_equal(a, first[mask]) and np.array_equal(b, last[mask])
    for f in range(1078, 1271):
        t = f / spec.FPS
        assert np.array_equal(flight.body(t, 70), motion.bend(first + flight.curl(t) * (last - first), t))
    print('Checked the rim, the bend, the attachment and 193 landing samples.')


if __name__ == '__main__':
    check()
    check_shutter()
    check_surface()
