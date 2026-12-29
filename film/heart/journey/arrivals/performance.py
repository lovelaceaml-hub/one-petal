"""Direction over the surveyed Morning cast, in local seconds starting at 147 s.

The step clock is allowed to breathe between marks. Neither support feet nor
the whole character are ever translated to simulate an acceleration.
"""
from contextlib import contextmanager
from dataclasses import replace
from functools import lru_cache
from math import atan2, cos, sin
from unittest.mock import patch

import numpy as np

from heart.people import walking as w
from heart.sunrise import arrivals

# A warm encounter on the left and an invitation to catch up on the right.
# The second person in each exchange stays in motion. A little space in
# front of the parked row lets the forward walker change direction gently.
BLOCK = {
    0: dict(cue=.21, beat=.567, swing=.158, stoop=.022),
    1: dict(cue=3.79, beat=.523, swing=.134, stoop=.013),
    2: dict(cue=5.41, beat=.618, swing=.157, stoop=.079),
    3: dict(cue=3.09, hold=1.62, turn=-.49, beat=.512, stride=.613,
            waypoints=((-13.3,-14.57),(-8.90,-13.61),(-4.96,-12.76),
                       (-5.04,-11.54),(-6.03,-9.70))),
    4: dict(cue=15.67, hold=0., turn=0., beat=.512, stride=.527, lead=0,
            waypoints=((3.6,-14.61),(-.58,-13.33),(-3.69,-11.95),
                       (-5.23,-10.56),(-5.50,-9.85))),
    5: dict(cue=22.45, beat=.573, stoop=.038, swing=.17),
    6: dict(cue=-3.58, beat=.539, stoop=.026),
    7: dict(cue=1.84, beat=.662, stoop=.073, swing=.102),
    8: dict(cue=7.25, beat=.493, stride=.674, swing=.24, stoop=.022),
    9: dict(cue=9.93, beat=.516, stride=.564, swing=.189, stoop=.025, lead=0),
    10: dict(cue=4.37, hold=1.18, pause_at=1, turn=.64, beat=.507,
             stride=.552, stoop=.018, swing=.154,
             waypoints=((17.1,-15.62),(9.28,-14.02),(6.62,-12.24),(5.36,-9.82))),
    11: dict(cue=20.14, beat=.620, stride=.616, stoop=.048, swing=.139, lead=1,
             waypoints=((20.47,-15.63),(10.2,-15.56),(7.34,-13.30),(5.96,-10.15))),
    12: dict(cue=23.00, beat=.504, stride=.522, swing=.17, stoop=.030,
             waypoints=((12.4,-16.5),(5.2,-15.98),(-1.60,-14.70),
                        (-4.90,-12.09),(-5.61,-9.97)))
}

# Local speed changes, specified as a smoothly gained or lost fraction of
# a second. The clock returns to the planned times by the next fixed mark.
TEMPO = {
    0: ((.078,.45,1.6,1.9,2.92),),
    1: ((-.147,-.5,.92,1.58,3.39),),
    2: ((.163,1.1,2.56,3.55,5.06),),
    3: ((.174,0.,1.03,1.74,2.98),(-.198,4.8,5.76,6.47,7.71)),
    4: ((-.47,2.26,3.75,4.39,7.21),),
    5: ((.223,5.25,6.46,7.13,9.6),),
    6: ((-.105,-.31,.65,.77,1.72),),
    7: ((-.096,2.10,3.28,3.77,5.35),),
    8: ((.215,.46,2.77,3.04,5.47),),
    9: ((-.335,1.19,2.91,3.68,5.14),),
    10: ((.26,.4,1.87,2.46,4.08),(-.116,5.58,6.62,7.30,8.71)),
    11: ((.49,1.69,3.96,4.36,7.75),),
    12: ((.349,.15,1.83,3.31,4.97),(-.24,5.37,6.86,7.46,9.42))
}

# Individual toe clearance, measured midway between support contacts.
CLEARANCE = (.005,-.004,.001,.008,-.003,.005,.001,-.005,.010,.004,-.002,.003,.003)
cue = w.cue


class Visitor(arrivals.Guest):
    def __init__(self, i):
        parts = list(w.CAST)
        parts[i] = replace(parts[i], **BLOCK[i])
        with patch.object(w, 'CAST', tuple(parts)):
            super().__init__(i)

    def contact(self, j):
        pos, front = super().contact(j)
        if hasattr(self, 'sole_adjustments'):
            pos[2] += self.sole_adjustments.get(j,0.)
        return pos,front

    def fit_soles(self, coat):
        # A horizontal shoe anchored at the ankle can cut into the uphill
        # surface by several millimetres. Solve the support height from the
        # lowest point on the *actual* fitted sole. Changing the print (not
        # the animated vertex) keeps the heel strike and toe roll continuous.
        adjustments = {}
        lo,hi = self.phase(np.array([self.first,self.first+16.]))
        for side,bone in ((1,w.R_THIGH+2),(-1,w.L_THIGH+2)):
            sole = coat.xyz[(coat.weights[:,bone]>.999) & (coat.xyz[:,2]<.0001)]
            local = (sole.astype(float)-w.X*.093*side)*self.scale
            key = self.part.lead if side>0 else 1-self.part.lead
            for j in range(int(np.floor(lo))-3,int(np.ceil(hi))+4):
                if j%2 != key:
                    continue
                pt,front = super().contact(j)
                toe = .051+.028*cos(self.index*1.4+side)
                yaw = atan2(-front[0], front[1])-side*toe
                surface = pt + local@w.rz(yaw).T
                clearance = min(z-w.level(x,y) for x,y,z in surface)
                adjustment = .00015-clearance
                if abs(adjustment)>.012:
                    raise ValueError('Inspect a step across a discontinuity in the survey')
                adjustments[j] = adjustment
        self.sole_adjustments = adjustments
        for j,dz in adjustments.items():
            self.prints[0,j,2] += dz
        self.plan_support()

    def steps(self):
        super().steps()
        phase = self.phase

        def clock(t):
            u = np.asarray(t)
            elapsed = u + sum(offset*w.pulse(u, *marks)
                              for offset, *marks in TEMPO[self.index])
            return phase(elapsed)
        self.phase = clock

    def soles(self, q, side):
        # Keep the original heel and toe pivots. The free foot passes a
        # little higher or closer to the ground according to the person.
        shoe = super().soles(q, side)
        key = self.part.lead if side > 0 else 1-self.part.lead
        k = np.abs((q-key) % 2.-1.)
        flight = np.maximum(0., 1.-(k/.385)**2)**3
        shoe[:, 2] += flight*(CLEARANCE[self.index] + .0017*side)
        return shoe

    def turn_to(self,t,s,f,index):
        person = self.company[index]
        v = person.sample(person.support, t)[:3] - self.point(s)
        v[2] = 0.
        return atan2(w.cross(f,v)[2],w.dot(f,v))

    def gaze(self, t, s, f):
        i = self.index
        if i not in (3,4,10,11,12):
            look,nod = super().gaze(t,s,f)
            if i == 8:
                # Check the access aisle, then glance towards the porch.
                look -= .56*cue(t,2.28,2.86,3.15,3.74)
            if i == 9:
                nod += .089*cue(t,2.26,2.54,2.60,3.03)
            return look,nod
        ahead = self.heading(s+.31, .36)
        lead = atan2(w.cross(f,ahead)[2], w.dot(f,ahead))
        look = .041*sin(1.24*t+i) + .032*cos(2.04*t+.7*i)
        nod = strength = 0.
        if i==3:
            target = self.turn_to(t,s,f,4)
            strength = .91*cue(t,1.09,1.89,4.43,5.22)
            nod = .105*cue(t,3.58,3.82,3.9,4.20)
        elif i==4:
            target = self.turn_to(t,s,f,3)
            strength = .91*cue(t,1.90,2.55,4.72,5.49)
            nod = .151*cue(t,4.21,4.48,4.57,4.91)
        elif i==10:
            # Side glance before the feet settle, yielding the lead.
            target = self.turn_to(t,s,f,11)
            strength = .95*cue(t,2.63,3.52,5.22,6.17)
            nod = .092*cue(t,4.29,4.57,4.67,4.98)
        elif i==11:
            target = self.turn_to(t,s,f,10)
            strength = .84*cue(t,3.41,4.09,5.77,6.44)
            nod = .134*cue(t,4.92,5.19,5.30,5.67)
        else:
            target = -.63
            strength = cue(t,2.62,3.36,3.97,4.68)
            nod = .081*cue(t,3.95,4.31,4.56,5.04)
        return lead*(1.-strength) + w.blend(look, max(-1.57,min(1.57,target)), strength),nod

    def gesture(self, t, side):
        i = self.index
        if i==3 and side>0:
            # One open palm, with a small second movement of the wrist.
            a = cue(t,1.65,2.46,2.99,3.81)
            b = cue(t,2.22,2.54,2.63,2.96)-.53*cue(t,2.62,2.92,3.02,3.30)
            return a,.89,.58,2.64+.16*b,-.03+.29*b,1.24-.14*b
        if i==4 and side<0:
            a = cue(t,2.72,3.37,3.82,4.64)
            return a,.61,.38,2.46+.16*sin(5*t),.17,1.10
        if i==10 and side<0:
            # A palm out towards the other walker. Hold the thought as
            # weight moves to the standing leg, then let the hand fall.
            b = cue(t,4.08,4.48,4.62,5.07)
            return cue(t,3.41,4.15,4.68,5.51),.28,.31,1.78-.24*b,.51+.16*b,-1.02
        if i==11 and side>0:
            b = cue(t,5.13,5.39,5.55,5.88)
            return cue(t,4.60,5.27,5.79,6.49),.34,.17,1.39+.21*b,.19+.08*b,-.71
        if i==12 and side<0:
            return cue(t,1.14,1.89,3.81,4.73),.072,.154,1.93,-.38,-.67
        if i==9 and side<0:
            return cue(t,1.24,1.93,2.36,3.29),.95,.034,3.50,-.21,-.13
        return super().gesture(t,side)


_morning_cast = arrivals.cast.__wrapped__


@lru_cache(1)
def cast():
    # Build with the same patterns and dye lots as the approved study.
    # Bypass only the original single-entry cast cache.
    with patch.object(arrivals, 'Guest', Visitor):
        company = _morning_cast()
    for person,coat in zip(*company[:2],strict=True):
        person.fit_soles(coat)
    return company


@contextmanager
def directed():
    """Use the new company only while posing, baking or inspecting this cut."""
    with patch.object(arrivals, 'cast', cast):
        yield
