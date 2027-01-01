"""Retain the planted legs and replace all the torso and arm transforms."""
from math import pi, sin, cos
import numpy as np
from recut.walking import (
    rx,ry,rz,frame,blend,shoulder,Z,HIP,PELVIS,CHEST,HEAD,BAG,L_THIGH,R_THIGH)
from .gait import gesture_frame

# Rest flexion and difference between arms. Shoulders droop independently.
RELAX = np.array([.31,.49,.37,.42,.58,.29,.53,.41,.33,.49,.55,.39,.61])
TILT  = np.array([-.014,.015,-.016,.019,.004,-.022,.019,-.019,.009,.006,.018,-.011,.017])


def shoulders(person,t,j):
    i,p = person.index,person.part
    q = person.phase(t)
    rest = person.waiting(q)
    active = 1.-rest
    s = person.distance(q)
    forward = person.heading(s,.27)
    F = frame(forward)
    look,nod = person.gaze(t,s,forward)
    scale = person.scale
    a = gesture_frame(i,q-p.lead)
    # The support solver is authoritative at the sacrum and both feet.
    # Read the spine and neck hinges in world space before reposing.
    def pos(b,z):
        return j[b,3].astype(float)+j[b,2].astype(float)*z
    def set_joint(b,r,o,anchor):
        j[b,:3] = r.T*scale
        j[b,3] = o-r@(anchor*scale)
    pivot = HIP+.13
    spine = pos(PELVIS,pivot)
    st = pi*(q-p.lead)
    drift = sin(t*1.96+.44*i)
    rib = .31*look+.72*p.turn*rest+.024*sin(1.68*t+i*.72)
    # The shoulder on the advancing side comes back as the leg comes
    # through. Blend through the neutral period of the recorded walk.
    yaw = rib+active*(.701*a[0]+(.084 if i==11 else .066)*sin(st-.28))
    roll = TILT[i]-.79*a[1]*active+.024*rest*sin(2.02*t+i)+.006*drift
    lean = p.stoop+.54*a[2]*active+.0085*cos(t*1.62+.33*i)+.37*nod
    if i==11:
        roll += .038*sin(.73*t-.95)+.011*cos(st+.39)
        lean += .018*cos(2.1*t-.64)
    if i==10:
        from heart.people.walking import cue
        yaw += .109*cue(t,3.85,4.53,5.,5.81)
        roll += .036*cue(t,3.93,4.73,4.92,5.48)
    chest = F@rz(yaw)@rx(-lean)@ry(roll)
    spine += (.015*a[3]*active+.007*rest*sin(1.92*t+i))*F[:,0]
    set_joint(CHEST,chest,spine,Z*pivot)
    # The cervical column projects forward. A small anticipatory eye line
    # change leads the face round, then the chest takes up the turn.
    neck = spine+chest@(Z*(1.487-pivot)*scale)
    eye = min(1.075,max(-1.075,look-rib))
    tilt = (.025*sin(1.43*t+.37*i)+.033*rest+.48*a[5]*active
            -.14*eye-.008*cos(st))
    pitch = -.033-nod+.009*drift-.33*a[4]*active+.012*sin(2.*st+.35)*active
    pitch -= .136*person.downlook(s)
    head = F@rz(rib+eye+.012*sin(st)*active)@ry(tilt)@rx(pitch)
    set_joint(HEAD,head,neck,Z*1.487)
    for k,side,ref in ((R_THIGH,1,10),(L_THIGH,-1,6)):
        bag = person.style[-1]==side
        w,up,aside,fore,lateral,hand = person.gesture(t,side)
        lift,out,bent,away = a[ref:ref+4]
        # Each arm responds to the measured motion as well as the current
        # stride length. Gradually settle both hands as the feet stop.
        gain = .44 if bag else 1.
        lead = side*sin(st+.13+.077*cos(.62*i))
        natural = .841*lift+(.61*p.swing+.018)*lead
        ease = .03*sin(1.73*t+i+side)+.019*sin(.82*t-i)
        b0 = -.086-.056*cos(.58*i)+ease+.021*side
        if bag:
            b0 = -.055+.33*ease
        sh_pitch = b0+active*gain*natural
        flex = (.211 if bag else RELAX[i]+.097*side*cos(i*.96)+.058*drift)
        fore_pitch = sh_pitch+flex+active*gain*(.76*(bent-lift-.18)+.035*lead)
        fore_pitch = max(sh_pitch+.124,fore_pitch)
        lateral0 = (.189 if bag else .132)+.52*active*(out-.107)
        lateral1 = (.052 if bag else -.034)+.37*active*(away-.112)
        if bag and s>0.:
            # Draw the case a little closer approaching the narrow doorway.
            ease_in = min(1.,s/1.42)**2*(3.-2.*min(1.,s/1.42))
            lateral0 -= .076*ease_in
            lateral1 -= .025*ease_in
        if rest and not bag:
            # Soft hand placement after the greeting. Move towards the
            # waist while the hand on the other side still bears weight.
            sh_pitch += rest*.231
            fore_pitch += rest*(1.09 if i==3 else .96)
            lateral1 -= .413*rest
            lateral0 += .031*rest
        upper = chest@rx(blend(sh_pitch,up,w))@ry(-side*blend(lateral0,aside,w))
        twist = (.072 if bag else -.184+.14*sin(.67*i+t*.87))
        lower = chest@rx(blend(fore_pitch,fore,w))@ry(-side*blend(lateral1,lateral,w))
        lower = lower@rz(side*blend(twist,hand,w))
        sh = shoulder(side,person.fitted)
        # Let the clavicle come forward with the upper arm. Skin weights
        # on the sleeve cap hold it to the shoulder during the wave.
        reach = .028*sin(blend(sh_pitch,up,w))+.008*active*lead*gain
        drop = -.013-.008*bag+.009*side*drift+.023*w*max(0.,up)
        start = spine+chest@((sh-Z*pivot+np.array([-.008*side,reach,drop]))*scale)
        elbow = start+upper@(-.297*scale*Z)
        # Collision envelope on the pelvis, in the same coordinates as
        # the tailoring. A relaxed hand brushes past the jacket. Avoid
        # popping by using a soft maximum across wrist, palm and fingers.
        probes = np.array([[0.,.001,-.218],[-.009*side,.006,-.285],
                           [-.028*side,.005,-.344],[-.040*side,0.,-.378]])
        local = (elbow-j[PELVIS,3]+(probes@lower.T)*scale)@j[PELVIS,:3].T/scale**2
        x,y,z = local.T
        half = np.interp(z,[.70,.84,1.,1.16,1.31],[.195,.202,.187,.176,.193])
        width = half*(1.033 if person.fitted else 1.058)
        radius = np.maximum(.001,1.-(y/.153)**2)
        free = (width+.012)*np.sqrt(radius)-side*x
        limit = np.logaddexp.reduce(np.r_[0.,free]*119.)/119.
        correction = 1.015*min(.146,limit)
        if correction>.00003:
            raised = blend(lateral0,aside,w)+correction*1.51
            opened = blend(lateral1,lateral,w)+correction*1.61
            upper = chest@rx(blend(sh_pitch,up,w))@ry(-side*raised)
            lower = chest@rx(blend(fore_pitch,fore,w))@ry(-side*opened)
            lower = lower@rz(side*blend(twist,hand,w))
            elbow = start+upper@(-.297*scale*Z)
        set_joint(k+3,upper,start,sh)
        set_joint(k+4,lower,elbow,sh-.297*Z)
        if bag:
            handle = sh+np.array([side*.007,0.,-.606])
            at = elbow+lower@((handle-sh+.297*Z)*scale)
            swing = .056*lead*active+.038*sin(2.*st-.65)*active+.024*drift
            held = F@rz(yaw+.058*sin(st)*active)@ry(-.053*side)@rx(swing)
            set_joint(BAG,held,at,handle)
    return j
