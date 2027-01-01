"""Hand choreographed arrivals for the last fifteen seconds of Heart.

Coordinates in metres relative to the centre of the entrance wall. North
is positive Y. The editing clock is local seconds. A shot may be sampled
at any fractional time, including a shutter opening between film frames.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import cos, sin, pi, sqrt, hypot, floor
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicSpline, PchipInterpolator

from recut.walking import (
    ORG, level, curb, LEG, HEEL, HIP, KNEE, PELVIS, CHEST, HEAD, NB, BAG,
    L_THIGH, R_THIGH, X, Z, dot, cross, unit, frame, bone,
    rx, ry, rz, hip, shoulder, ease, blend
)
from .tailoring import Wardrobe


@dataclass(frozen=True)
class Part:
    side: int
    cue: float           # time at curb, or beginning of a marked hold
    lane: float          # lateral offset in the access aisle
    height: float
    stride: float        # length of one step, in metres
    beat: float          # average seconds from one support to the next
    stance: float        # biases the proportion of a stride in support
    lead: int
    swing: float
    stoop: float
    # Coat, skirt or trousers, hair, skin, haircut, hand carrying a bag
    wardrobe: tuple
    # Plan positions measured in church coordinates, approaching the aisle
    waypoints: tuple
    # At a marked stop the body settles over both feet before resuming.
    hold: float = 0.
    pause_at: int = 0
    turn: float = 0.


# Each person has an independent set of marks, pace, step length and bearing.
# Two friends (3, 4) notice one another in the open lane in front of the cars.
# The last two approach as the earlier arrivals pass behind the tower.
CAST = (
    Part(-1, .35, -.16, 1.82, .674, .552, .592, 0, .194, .027,
         ('313f57', None, '211c1e', 'c18362', 0, 0),
         ((-12.3,-13.9),(-7.9,-12.4),(-5.98,-10.0))),
    Part(-1, 4.01, -.35, 1.62, .493, .549, .629, 1, .143, .043,
         ('bfd1df', '495970', '35302e', '9e6a4d', 3, 1),
         ((-4.0,-15.1),(-5.1,-12.5),(-5.45,-9.8))),
    Part(-1, 5.14, .31, 1.77, .548, .602, .627, 1, .163, .066,
         ('595c60', None, '766c60', 'ba8868', 1, 0),
         ((-9.2,-15.),(-7.2,-12.1),(-6.15,-9.7))),
    Part(-1, 3.42, .28, 1.69, .615, .481, .583, 0, .201, .031,
         ('bc757a', '98545e', '483023', 'd59472', 5, -1),
         ((-14.0,-13.6),(-9.12,-12.4),(-6.28,-11.29),(-6.08,-9.84)),
         2.25, 2, -.67),
    Part(-1, 5.08, -.28, 1.64, .555, .490, .615, 1, .147, .018,
         ('efe5d3', 'a57956', '2b1e20', 'a5694d', 2, 1),
         ((2.9,-17.2),(-1.2,-14.58),(-4.93,-11.77),(-5.55,-9.85)),
         1.11, 2, .41),
    Part(-1, 24.78, .12, 1.79, .508, .584, .589, 1, .205, .047,
         ('2d3540', None, '241d1a', 'd89c75', 0, 1),
         ((-23.1,-14.66),(-16.1,-14.08),(-9.54,-13.58),(-6.37,-10.41))),
    Part(1, -3.38, -.08, 1.66, .540, .526, .611, 0, .160, .015,
         ('abbcac', '526b63', '352321', 'c4886e', 4, -1),
         ((1.,-13.9),(3.83,-11.6),(5.20,-9.8))),
    Part(1, 1.38, .13, 1.73, .543, .646, .647, 1, .113, .088,
         ('4a4950', None, '81807d', 'a4745e', 1, 0),
         ((11.8,-14.4),(7.22,-11.4),(5.8,-9.65))),
    Part(1, 7.82, -.13, 1.84, .689, .484, .569, 0, .247, .040,
         ('354b67', None, '191718', '80533c', 0, -1),
         ((-.9,-16.3),(3.64,-14.24),(5.10,-11.05))),
    Part(1, 9.84, .18, 1.60, .552, .497, .600, 1, .159, .022,
         ('b77f6b', '774b4e', '32211c', 'b77a58', 3, 1),
         ((14.9,-12.4),(9.28,-11.25),(6.5,-10.14))),
    Part(1, 18.44, -.18, 1.71, .540, .567, .614, 0, .150, .027,
         ('e5dbcb', '67665e', '382727', 'd6a07e', 4, 0),
         ((16.8,-15.97),(10.22,-14.3),(6.3,-12.2),(5.41,-9.8))),
    Part(1, 19.72, .15, 1.78, .611, .624, .617, 0, .173, .062,
         ('453f3c', None, '37251f', 'b48664', 1, 0),
         ((20.47,-15.63),(10.2,-15.26),(7.15,-13.),(5.96,-10.15))),
    Part(-1, 23.19, -.14, 1.61, .532, .559, .639, 0, .108, .052,
         ('76a89e', '345861', '272423', 'bb8468', 3, 1),
         ((11.8,-16.21),(5.1,-15.8),(-1.23,-13.9),(-4.37,-11.8),(-5.65,-9.91)))
)


def cue(t, start, peak, release, end):
    """Raised between two smooth transitions, zero outside the marks."""
    return ease((t-start)/(peak-start)) * ease((end-t)/(end-release))


def sampled(x, y):
    """Read a monotone cubic through an evenly sampled lookup.

    Retain the original knots as well as interpolated samples to keep
    flat portions of a hold exactly constant.
    """
    a = np.concatenate([np.linspace(u, v, 40, endpoint=False)
                        for u, v in zip(x, x[1:])] + [np.array([x[-1]])])
    v = PchipInterpolator(x, y)(a)
    return lambda q: np.interp(q, a, v)


def smooth(x):
    u = np.clip(x,0.,1.)
    return u*u*(3.-2.*u)


def pulse(t,start,peak,release,end):
    return smooth((t-start)/(peak-start))*smooth((end-t)/(end-release))


class Route:
    def __init__(self, index):
        self.index = index
        p = self.part = CAST[index]
        self.side = p.side
        self.style = p.wardrobe
        self.fitted = self.style[1] is not None
        self.scale = p.height / 1.752
        self.path()
        self.steps()
        # Negative step numbers count back from the curb and are mapped
        # to the far end of the arrays using NumPy's negative indexing.
        ids = [*range(56),*range(-56,0)]
        self.prints = np.array([self.contact(i) for i in ids]).transpose(1,0,2)
        self.plan_support()

    def path(self):
        p = self.part
        # The approaches use distinct curves, then meet the two real aisles.
        gate = (5.84 if p.side < 0 else 5.54) + p.lane
        center = (5.41 if p.side < 0 else 5.30) + .49*p.lane
        way = np.array([*p.waypoints, (gate*p.side, -8.42)])
        s = np.r_[0., np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
        d = np.linspace(0., s[-1], 351)
        start = way[1]-way[0]
        start /= np.linalg.norm(start)
        path = CubicSpline(s, way, axis=0, bc_type=((1, start),(1, [0.,1.])))
        prefix = way[0]+start*np.linspace(-26,0.,128,endpoint=False)[:,None]
        approach = path(d)
        # The slower parts of a turn start a little before the column.
        t = np.linspace(0., 1., 215)[1:]
        x = p.side * (gate + (center-gate)*t*t*(3.-2.*t))
        y = -8.42 + (8.42-1.78)*t
        gate_path = np.column_stack((x,y))
        a = np.linspace(0., pi*.5, 101)[1:]
        radius = 1.78-.739
        bend = np.column_stack((p.side*(center+radius*(np.cos(a)-1)),
                                -1.78+radius*np.sin(a)))
        threshold = np.array([[2.33*p.side,-.739]])
        hall = np.column_stack((p.side*(2.33-.945*np.sin(a)),
                                -.739+.945*(1.-np.cos(a))))
        # Diverge inside the hall, out of the camera's view.
        tail = np.linspace(0., 1., 88)[1:]
        inner = np.column_stack((p.side*(1.385+(self.index%3)*.79*tail**2*(3.-2.*tail)),
                                 .206+6.2*tail))
        self.xy = np.vstack((prefix, approach, gate_path, bend, threshold, hall,
                             inner, [[inner[-1,0], 31.]]))
        arc = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(self.xy,axis=0),axis=1))]
        aisle = slice(len(prefix)+len(approach),len(prefix)+len(approach)+len(x))
        self.arc = arc - np.interp(0.,y+np.array([curb(w) for w in x]),arc[aisle])
        self.basez = np.array([level(*q) for q in self.xy])
        # Gain the height of the curb through the step, before the next
        # shoe lifts. The feet themselves take their exact surveyed heights.
        lo, hi = -.33,.42
        low, high = np.interp([lo, hi], self.arc, self.basez)
        u = np.clip((self.arc-lo)/(hi-lo),0.,1.)
        mask = (u>0)&(u<1)
        self.basez[mask] = blend(low,high,u[mask]**2*(3.-2.*u[mask]))
        if p.hold:
            self.at = np.interp(s[p.pause_at], d,
                                self.arc[len(prefix):len(prefix)+len(approach)])

    def steps(self):
        """Plan each footfall in space before assigning it a time.

        The curb is between steps 0 and 1. Steps tighten on turns, briefly
        lengthen in an open stretch and differ a little on the two sides.
        At a stop, two adjacent prints lie almost side by side.
        """
        p, i = self.part, self.index
        ids = np.arange(-56,57)
        k = -ids[0]
        distances = np.empty(len(ids))
        distances[k:k+2] = (-.309,.274)
        for sign, first in ((-1, k),(1,k+1)):
            for j in range(first,len(ids)-1 if sign>0 else 0,sign):
                g, s = ids[j], distances[j]
                length = p.stride*(1.+.034*sin(1.09*g+3.75*i)+.026*cos(.523*g-.72*i)
                                   +.018*(-1.)**g)
                # A tighter corner is negotiated in shorter steps.
                a, b = self.heading(s-.29), self.heading(s+.29)
                length *= 1.-.16*ease(5.*(1.-dot(a,b)))
                length *= 1.-.094*cue(s,-2.,-.37,4.6,5.8)
                distances[j+sign] = s+sign*length
        if p.hold:
            h = int(np.argmin(np.abs(.5*(distances[1:]+distances[:-1])-self.at)))
            # Four prints braking and two restarting. Keep both feet down
            # throughout the greeting, planted on different sides of the path.
            distances[:h-1] += self.at-.064-1.73*p.stride-distances[h-2]
            distances[h-1:h+3] = [self.at-.064-.66*p.stride, self.at-.064,
                                   self.at+.064, self.at+.064+.64*p.stride]
            end = h+3
            dy = self.at+.064+1.61*p.stride-distances[end]
            distances[end:k] += np.linspace(dy,0.,k-end)
            self.rest_phase = float(ids[h]+.5)
        self.distance = sampled(ids, distances)
        intervals = []
        for j, s in zip(ids,distances):
            # A little natural variation, with slower steps at the door.
            duration = p.beat*(1.+.047*sin(.63*j+3.13*i)+.025*cos(.89*j+.62*i)
                               +.019*(-1.)**j)
            duration *= 1.+.09*cue(s,-1.7,-.6,.1,.95)+.046*cue(s,1.,1.6,3.8,4.4)
            intervals.append(duration)
        timeline = np.r_[0., np.cumsum(intervals[:-1])]
        phases = ids.astype(float)
        if p.hold:
            t0 = timeline[h]+.73*p.beat
            t1 = t0+p.hold
            timeline[h+1:] += t1+.73*p.beat-timeline[h+1]
            timeline = np.insert(timeline,h+1,[t0,t1])+p.cue-t0
            phases = np.insert(phases,h+1,[self.rest_phase,self.rest_phase])
        else:
            timeline += p.cue-.5*(timeline[k]+timeline[k+1])
        self.phase = sampled(timeline, phases)
        self.times = timeline
        self.marks = phases

    def point(self, s):
        return np.array([np.interp(s,self.arc,self.xy[:,0]),
                         np.interp(s,self.arc,self.xy[:,1]),0.])

    def heading(self, s, d=.18):
        return unit(self.point(s+d)-self.point(s-d))

    def waiting(self, q):
        return 1.-ease(abs(q-self.rest_phase)/.91) if self.part.hold else 0.

    def contact(self, j):
        p = self.part
        s = self.distance(j)
        f = self.heading(s,.19)
        w = self.waiting(j)
        side = 1 if j%2==p.lead else -1
        lateral = (.069+.007*cos(4.31*self.index)+.029*w)*side
        pt = self.point(s) + lateral*cross(f,Z)
        pt[2] = level(*pt[:2])+.0014
        f = rz(p.turn*w)@f
        return pt, f

    def soles(self,q,side):
        """World-space ankle xyz, shoe yaw and pitch along the step chart."""
        p = self.part
        base = p.lead if side > 0 else 1-p.lead
        stance = .538 + .45*(p.stance-.57)
        i = base + 2*np.floor((q-base+stance)*.5).astype(int)
        k = q-i
        origins, facing = self.prints
        pos, f = origins[i], facing[i]
        nxt, front = origins[i+2], facing[i+2]
        pitch_up = .156+.027*np.sin(1.2*i+2*self.index)
        push = .409+.043*np.sin(.735*i+.61*self.index)
        u = np.clip((k-stance)/(2.*(1.-stance)),0.,1.)
        a = (smooth(u)-.086*np.sin(pi*u)**2)[:,None]
        v = pos+(nxt-pos)*a
        z = nxt[:,2]-pos[:,2]
        lift = z>.045
        v[lift,2] = pos[lift,2]+z[lift]*smooth(u[lift]/.325)
        height = .036+.007*np.sin(.75*i+2.*self.index)+.092*np.maximum(0.,z)
        v[:,2] += height*np.maximum(0.,np.sin(pi*u))**1.58+.014*pulse(u,.54,.74,.80,1.)
        end_pitch = .156+.027*np.sin(1.2*(i+2)+2*self.index)
        flight = blend(-push,end_pitch,smooth((u-.14)/.64))-.092*pulse(u,0.,.18,.25,.53)
        planted = pitch_up*smooth((-k-stance+.215)/.215)-push*smooth((k-.204)/(stance-.204))
        pitch = np.where(k>stance,flight,planted)
        if p.hold:
            pitch *= smooth(abs(q-self.rest_phase)/.91)
        vdir = f+(front-f)*a
        toe_out = .051+.028*cos(self.index*1.4+side)
        yaw = np.unwrap(np.arctan2(-vdir[:,0],vdir[:,1]))-side*toe_out
        pivot = np.where(pitch>0,-.074,.191 if self.fitted else .201)
        off = (pivot*(1.-np.cos(pitch))-HEEL*np.sin(pitch))*self.scale
        v[:,0] -= off*np.sin(yaw)
        v[:,1] += off*np.cos(yaw)
        v[:,2] += (HEEL*np.cos(pitch)-pivot*np.sin(pitch))*self.scale
        return np.column_stack((v,yaw,pitch))

    def plan_support(self):
        """Find a smooth trajectory below the extension limit of both legs.

        Looking a fraction of a second ahead lets the pelvis start to lower
        before the new heel strikes. Filtering a pose after rendering would
        also move the planted feet. Here only the hip height is smoothed.
        """
        self.rate = 120
        self.first = -.50
        t = self.first + np.arange(1+16*self.rate)/self.rate
        p, scale = self.part,self.scale
        q = self.phase(t)
        s = self.distance(q)
        self.shoes = {side:self.soles(q,side) for side in (-1,1)}
        st = pi*(q-p.lead)
        rest = 1.-smooth(abs(q-self.rest_phase)/.91) if p.hold else np.zeros_like(q)
        active = 1.-rest
        sway = np.cos(st)*active
        roll = (.018+.005*sin(1.5*self.index))*sway
        shift = .042*np.sin((t-p.cue)*1.85+.21)*rest
        lateral = (.022+.005*sin(self.index*1.55))*sway+shift
        advance = .004*np.sin(2.*st-.11)*active+.008*rest*np.sin(t*2.1)
        twist = p.turn*rest-.076*np.sin(st)*active
        tilt = -roll+shift*.72
        def xy(d):
            return np.column_stack([np.interp(d,self.arc,axis) for axis in self.xy.T])
        path = xy(s)
        f = xy(s+.27)-xy(s-.27)
        f /= np.linalg.norm(f,axis=1)[:,None]
        r = np.column_stack([f[:,1],-f[:,0]])
        offset = (lateral[:,None]*r+advance[:,None]*f)*scale
        path += offset
        bob = (.022+.002*sin(2.17*self.index))*np.cos(2.*st-.14)
        nominal = .922+.017*rest+bob*active+.002*np.sin(1.44*t+self.index)
        z = np.interp(s,self.arc,self.basez)+scale*nominal
        limit = z.copy()
        for side in (-1,1):
            leg = .093*side*np.cos(tilt)+HIP*np.sin(tilt)
            hip_xy = path+(r*np.cos(twist)[:,None]+f*np.sin(twist)[:,None])*(scale*leg[:,None])
            hip_z = scale*(HIP*(np.cos(tilt)-1.)-.093*side*np.sin(tilt))
            shoe = self.shoes[side]
            reach = ((2*LEG-.004)*scale)**2-np.sum((hip_xy-shoe[:,:2])**2,axis=1)
            limit = np.minimum(limit,shoe[:,2]+np.sqrt(np.maximum(.20,reach))-hip_z)
        # Spread a local dip in the limit over its approach and release.
        # A bounded curvature keeps the head quiet through weight transfer.
        z = limit.copy()
        for d in range(1,23):
            cap = 2.82*(d/self.rate)**2
            z[d:] = np.minimum(z[d:],limit[:-d]+cap)
            z[:-d] = np.minimum(z[:-d],limit[d:]+cap)
        z = gaussian_filter1d(z,.044*self.rate)
        z -= gaussian_filter1d(np.maximum(z-limit,0.),.017*self.rate)*1.20
        self.support = np.column_stack([path,z,twist,tilt])

    def sample(self,tab,t):
        key = max(0.,min(len(tab)-1.000001,(t-self.first)*self.rate))
        a = int(key)
        return blend(tab[a],tab[a+1],key-a)

    def foot(self,t,side):
        ankle = self.sample(self.shoes[side],t)
        return ankle[:3], rz(ankle[3])@rx(ankle[4])

    def gaze(self,t,s,f):
        """Look at the other person, then look ahead of the body on a turn."""
        other = None
        strength = 0.
        nod = 0.
        if self.index==3:
            other = 4
            strength = cue(t,1.16,1.92,5.54,6.56)+.57*cue(t,7.12,7.92,8.51,9.18)
            nod = .116*cue(t,4.81,5.11,5.19,5.43)
        elif self.index==4:
            other = 3
            strength = cue(t,1.89,2.38,5.95,6.45)+.81*cue(t,7.79,8.59,9.2,10.08)
            nod = .157*cue(t,5.33,5.59,5.67,6.04)
        elif self.index==1:
            other = 2
            strength = .58*cue(t,.06,.82,1.82,2.68)
        elif self.index==2:
            other = 1
            strength = .79*cue(t,.97,1.51,3.17,4.11)
            nod = .097*cue(t,2.01,2.25,2.32,2.54)
        elif self.index==10:
            other = 11
            strength = .63*cue(t,.35,1.14,2.95,3.66)+.58*cue(t,5.63,6.32,7.14,7.76)
        elif self.index==11:
            other = 10
            strength = .89*cue(t,2.42,3.13,4.99,5.9)+.65*cue(t,6.71,7.44,8.19,9.1)
            nod = .132*cue(t,4.92,5.23,5.3,5.62)
        look = self.heading(s+.26,.36)
        lead = np.arctan2(dot(cross(f,look),Z),dot(f,look))
        target = .045*sin(.97*t+self.index*2.8)+.039*sin(1.61*t+.8*self.index)
        if strength>.001:
            companion = routes()[other]
            v = companion.point(companion.distance(companion.phase(t)))-self.point(s)
            angle = np.arctan2(dot(cross(f,v),Z),dot(f,v))
            target = blend(target,min(1.54,max(-1.54,angle)),strength)
        # An occasional quick check to the side, followed by a longer look
        # towards the entrance. No two turn their heads together.
        if self.index==5:
            target += .38*cue(t,7.,7.58,8.32,9.14)-.41*cue(t,10.,10.67,11.35,12.19)
        if self.index==8:
            target += .52*cue(t,.66,1.10,1.44,2.)
        if self.index==9:
            target -= .28*cue(t,3.41,4.06,4.29,4.81)
        if self.index==12:
            target += .56*cue(t,3.06,3.67,5.80,6.87)
        return float(lead+target), nod

    def gesture(self,t,side):
        """Return weight, elbow and forearm bearings, and wrist pronation."""
        i = self.index
        # A wave, then a smaller reply. The palm is open, facing the friend.
        if i==3 and side>0 and t<5.:
            w = cue(t,1.62,2.38,3.63,4.23)
            flutter = sin((t-2.29)*8.82)*cue(t,2.24,2.50,3.28,3.69)
            return w,.86,.50,2.74+.137*flutter,-.13+.19*flutter,1.33
        if i==4 and side<0:
            w = cue(t,2.76,3.43,4.18,4.96)
            return w,.67,.41,2.73+.109*sin(8.8*t),-.12+.084*sin(9.*t),1.27
        # A short, open-handed phrase in a conversation.
        if i==1 and side<0:
            return cue(t,.42,1.03,1.74,2.54),.26,.217,1.64+.16*sin(6.*t),.245,-.49
        if i==2 and side>0:
            return cue(t,1.93,2.69,3.29,3.85),.31,.09,1.83,-.11,-.76
        if i==10 and side<0:
            return cue(t,1.12,1.79,2.75,3.51),.31,.19,1.92+.15*sin(t*6.),.34,-.84
        if i==11 and side>0:
            return cue(t,3.67,4.47,5.47,6.34),.27,.16,1.64+.16*cos(t*6.),.14,-.48
        # A cuff pulled back, and a loose lock tucked behind one ear.
        if i==7 and side>0:
            return cue(t,-.83,-.22,.53,1.43),.59,-.15,2.79,-.61,.15
        if i==9 and side<0:
            return cue(t,2.34,3.28,3.86,4.62),1.03,.02,3.69,-.28,-.10
        if i==5 and side<0:
            return cue(t,8.32,9.11,9.64,10.19),.41,-.11,2.79,-.49,-.15
        if i==3 and side>0:
            return cue(t,6.87,7.51,8.30,8.94),.25,.12,1.3,.24,-.24
        return 0.,0.,0.,0.,0.,0.

    def joints(self,t):
        p, scale = self.part, self.scale
        q = self.phase(t)
        s = self.distance(q)
        rest = self.waiting(q)
        active = 1.-rest
        support = self.sample(self.support,t)
        center = support[:3]
        facing = self.heading(s,.27)
        F = frame(facing)
        fr,rt = F[:,1],F[:,0]
        st = pi*(q-p.lead)
        sway = cos(st)*active
        swing = sin(st)*active
        roll = (.018+.005*sin(1.5*self.index))*sway
        weight = .042*sin((t-p.cue)*1.85+.21)*rest
        look,nod = self.gaze(t,s,facing)
        twist = p.turn*rest
        tilt = .010*sin(.93*t+self.index)+.005*cos(1.41*t+2*self.index)
        pelvis = F@rz(support[3])@ry(support[4])
        rib_yaw = .72*twist+.31*look+.068*swing
        chest = F@rz(rib_yaw)@rx(-p.stoop+tilt-.34*nod)@ry(roll*.69-.55*weight)
        out = np.empty((NB,4,3),np.float32)
        def bind(i,r,pt,ref):
            out[i,:3] = r.T*scale
            out[i,3] = pt-r@(scale*ref)
        bind(PELVIS,pelvis,center,Z*HIP)
        spine = center+pelvis@(Z*.13*scale)
        bind(CHEST,chest,spine,Z*(HIP+.13))
        neck = spine+chest@(Z*(1.487-HIP-.13)*scale)
        eye = min(1.04,max(-1.04,look-rib_yaw))
        head = F@rz(rib_yaw+eye+.015*swing)@ry(-.026*sway+.045*rest)
        gaze = -.042+tilt+.017*sin(2.*st+.61)*active-nod
        # Glance at the lip of the sidewalk before stepping up.
        gaze -= .12*cue(s,-1.72,-1.09,-.75,-.05)
        bind(HEAD,head@rx(gaze),neck,Z*1.487)
        for k,side in ((R_THIGH,1),(L_THIGH,-1)):
            foot,shoe = self.foot(t,side)
            P = center+scale*(pelvis@hip(side)-HIP*Z)
            ray = foot-P
            bend = unit(ray)
            front = unit(fr+shoe[:,1]+pelvis[:,1]+side*.12*rt)
            rise = sqrt(max(1.e-8,(LEG*scale)**2-.25*dot(ray,ray)))
            knee = (P+foot)*.5+rise*unit(front-dot(front,bend)*bend)
            bind(k,bone(P,knee,rt)*[1.,1.,LEG/(HIP-KNEE)],P,hip(side))
            bind(k+1,bone(knee,foot,rt)*[1.,1.,LEG/(KNEE-HEEL)],foot,X*.093*side+Z*HEEL)
            bind(k+2,shoe,foot,X*.093*side+Z*HEEL)
            bag = self.style[-1]==side
            arm = side*active*(p.swing*(.43 if bag else 1.))*sin(st+.11+.09*cos(self.index))
            abduction = (.164 if bag else .092)+.015*sin(st+.31)*active+.011*sin(t+.64*self.index)
            base = -.116-.024*sin(2.62*self.index)
            elbow = .201+(.066 if bag else .099)*sin(st-.16)*side*active
            if self.index in (2,7,11):
                elbow += .123
            w,up,aside,fore,lateral,hand = self.gesture(t,side)
            shoulder_pitch = blend(base+arm,up,w)
            upper = chest@rx(shoulder_pitch)@ry(-side*blend(abduction,aside,w))
            lower_pitch = blend(base+elbow+arm,fore,w)
            lower = chest@rx(lower_pitch)@ry(-side*blend(abduction-.049,lateral,w))@rz(side*hand*w)
            sh = shoulder(side,self.fitted)
            a = spine+chest@((sh-Z*(HIP+.13))*scale)
            b = a+upper@(-.297*scale*Z)
            bind(k+3,upper,a,sh)
            bind(k+4,lower,b,sh-.297*Z)
            if bag:
                handle = sh+np.array([side*.007,0.,-.606])
                location = b+lower@((handle-sh+.297*Z)*scale)
                # Keep the weight of the bag below its handle.
                held = F@rz(rib_yaw)@ry(-.036*side)@rx(.64*arm+.016*swing)
                bind(BAG,held,location,handle)
        if not self.style[-1]:
            out[BAG] = out[PELVIS]
        return out


@lru_cache(1)
def routes():
    return [Route(i) for i in range(len(CAST))]


@lru_cache(1)
def actors():
    people = routes()
    wardrobes = [Wardrobe(g) for g in people]
    offsets = np.cumsum([0]+[len(w.xyz) for w in wardrobes])
    tris = np.concatenate([w.faces+n for w,n in zip(wardrobes,offsets)]).astype('i4')
    colors = np.concatenate([w.rgb for w in wardrobes]).astype('f4')
    return people,wardrobes,tris,colors


def geometry(t):
    """Return xyz, triangle indices and linear diffuse RGB per triangle.

    The face and colour arrays are shared between samples. Treat both as
    read-only. Only the vertices vary with time.
    """
    people,wardrobes,tri,colors = actors()
    return np.concatenate([w.pose(g,t) for g,w in zip(people,wardrobes)]),tri,colors
