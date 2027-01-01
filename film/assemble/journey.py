"""Flight 1 before and after the chosen pass through Paris and the canyon.

Read the actual acceleration, rise and turn of the lens on each path. The petal
is carried forward by a gust before the heavier camera follows. On a brake the
lens catches it. Bends and tumbles stay in petal_motion, including the handoff
to the real landing. No frame depends on the order in which it was rendered.
"""
import functools
import numpy as np
import spec
from assemble.flight_trials import flight_1 as trial
from assemble.petal_flight import PM
from world import path as world
from vegas import path as city
import route as garden

HZ = trial.HZ
T = np.arange(11 * HZ, 45 * HZ + 1) / HZ
soft, spring, limit = trial.soft, trial.spring, trial.lim
START, END = 11.75, 44.6

def ahead(v, seconds):
    return np.interp(T + seconds, T, v)

def rates():
    # Derive rates in each coordinate system before blending through the clouds.
    # A position difference between two countries would look like a huge gust.
    keys = np.arange(11 * 48, 23 * 48 + 1) / 48
    pos = np.array([garden._early(t) if t <= garden.TF else garden._path(t) for t in keys])
    def motion(keys, pos, heading):
        step = keys[1] - keys[0]
        vel = np.gradient(pos, step, axis=0)
        speed = np.maximum(np.linalg.norm(vel, axis=1), 1.e-4)
        values = (np.gradient(np.log(speed), step), np.gradient(heading, step),
                  np.degrees(np.arctan2(vel[:, 2], np.linalg.norm(vel[:, :2], axis=1))))
        return np.stack([np.interp(T, keys, v) for v in values])
    bloom = motion(keys, pos, garden._yaw(keys))
    # The first move backs away from the flower while still looking at it.
    bloom[2] *= spec.smooth(T, 16.9, 18.4)
    keys = np.arange(33 * 48, 45 * 48 + 1) / 48
    cams = [city.cam(t) for t in keys]
    vegas = motion(keys, np.array([c['pos'] for c in cams]), [c['h'] for c in cams])
    w = np.clip(T, 21.9, 34.3)
    speed = world.speed(w)
    globe = np.stack([np.gradient(np.log(speed), 1/HZ), world.turn(w),
                      np.degrees(np.arctan2(np.gradient(world.height(w), 1/HZ), speed))])
    return spec.mix(spec.mix(bloom, globe, spec.smooth(T, 21.9, 22.8)), vegas,
                    spec.smooth(T, 33.4, 34.25))

@functools.lru_cache(1)
def motion_table():
    push, turn, climb = rates()
    push = soft(push, .12)
    launch = ahead(spring(soft(np.maximum(push, 0), .16), .90, .80), .64)
    catch = ahead(spring(soft(np.maximum(-push, 0), .12), .95, .68), .13)
    arc = ahead(spring(soft(abs(turn), .10), .95, .70), .53)
    inside = ahead(spring(soft(turn, .19), .89, .72), .51)
    rise = ahead(soft(climb, .18), .10)
    # Width follows inverse optical distance. Use the fixed flight as the
    # rest position, so changing focal length never causes a change of scale.
    log_depth = .20*limit(launch, 5.) - .365*limit(catch, 4.2) + .013*limit(arc, 30.)
    log_depth = soft(limit(log_depth, 1.), .075)
    scale = np.exp(-log_depth)
    fw = .5 / np.tan(np.radians(spec.hfov(T) / 2))
    dx, dy = (np.interp(T, PM.D['t'], PM.D[k]) for k in ('dx', 'dy'))
    # Approach the inside of the turn before the camera. Over Giza, the
    # lens looks obliquely back at the ground. Take the heading into account.
    yaw = world.yaw(np.clip(T, 21.9, 34.3))*spec.smooth(T, 21.9, 22.75)
    nx = fw*np.tan(np.radians(.27*limit(inside, 36.)-.49*yaw)) + .00155*limit(inside, 35.)
    ny = -fw*np.tan(np.radians(.22*limit(rise, 34.)))
    x = (spec._px(T) - .5 + dx) * (scale**.42) + nx
    y = ((spec._py(T) - .5)*9/16 + dy) * (scale**.5) + ny
    x, y = soft(limit(x, .38), .06), soft(limit(y, .195), .06)
    late = lambda v: ahead(soft(v-soft(v, .9), .16), -.12)
    follow = spring(late(x), .80, .75)
    pan = limit(trial.PAN*follow, 1.6)
    tilt = limit(trial.TILT*spring(late(y), .80, .75), .66)
    roll = limit(trial.ROLL*np.gradient(follow, 1/HZ), .56)
    # At either end of the selected trial its movement already meets the
    # original path in position and speed. Ease this extension to the same path.
    weight = spec.smooth(T, START, 13.35)*(1-spec.smooth(T, 42.25, END))
    weight *= 1 - spec.smooth(T, trial.A-.92, trial.A) + spec.smooth(T, trial.B, trial.B+1.12)
    lens = weight*(1-spec.smooth(T, 41.8, spec.LAND['t0']))
    pan, tilt, roll = (v*lens for v in (pan, tilt, roll))
    a, b, c = np.radians([pan, tilt, roll])
    x, y = x - fw*np.tan(a), y - fw*np.tan(b)
    x, y = x*np.cos(c) + y*np.sin(c), y*np.cos(c) - x*np.sin(c)
    return x+.5, y*16/9+.5, log_depth, pan, tilt, roll, weight

def state(t):
    if t <= START or t >= END or trial.A <= t <= trial.B:
        return trial.state(t)
    x, y, depth, pan, tilt, roll, k = (float(np.interp(t, T, col)) for col in motion_table())
    x0, y0, w0 = PM.place(t)
    return dict(x=spec.mix(x0, x, k), y=spec.mix(y0, y, k),
                w=float(w0*np.exp(-depth*k)), pan=pan, tilt=tilt, roll=roll)
