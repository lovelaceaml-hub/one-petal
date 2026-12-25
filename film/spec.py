"""One Petal: the one shared clock and camera. Every section imports this. Do not copy numbers out of it."""
import numpy as np
from scipy.interpolate import PchipInterpolator as _P
FPS=24; DUR=78.75; N=1890; BPM=64; BAR=3.75
BOUNDS=[0,3.75,7.5,11.25,15,20.25,22.5,25.25,28,31,33.75,37.5,45,52.5,57,60,62.5,66.25,69.75,74,78.75]
# section: (first time rendered, last time rendered). Overlaps are crossfaded by assemble.py
SECTIONS=dict(micro=(0,9.5),bloom=(8.9,22.9),world=(22.1,34.1),vegas=(33.4,54.9),cosmos=(54.1,71.6),ending=(70.9,78.75))
FADES=[('micro','bloom',9.0,9.35),('bloom','world',22.3,22.7),('world','vegas',33.55,33.95),('vegas','cosmos',54.3,54.7),('cosmos','ending',71.0,71.5)]
def fr(t): return int(round(t*FPS))
def frames(s): a,b=SECTIONS[s]; return range(fr(a),min(N,fr(b)))
def smooth(t,a,b): x=np.clip((np.asarray(t,float)-a)/(b-a),0,1); return x*x*x*(x*(x*6-15)+10)
def mix(a,b,x): return a+(b-a)*x
# log10 of the frame width in metres at the subject
_S=_P(*zip((0,-9.3),(1,-9.22),(2,-8.87),(3,-8.4),(3.75,-7.9),(5,-6.7),(6.25,-5.4),(7.5,-4.3),(8.5,-3.75),(9.75,-2.6),(10.75,-1.75),(11.5,-1.25),(13,-0.1),(15,1.4)))
_L=_P(*zip((45,1.380),(52.5,1.146),(53.4,1.55),(54.3,2.75),(56.25,5.7),(57.3,7.25),(58.5,7.65),(59.5,9.5),(60.65,12.1),(61.65,13.15),(62.75,15.9),(64.3,20.1),(64.9,21.2),(66.1,21.6),(67.05,23.5),(67.85,25.1),(68.75,26.5),(69.75,27.3)))
def W_small(t): return 10**_S(np.clip(t,0,15))      # atom to tree, valid 0..15 s
def W_large(t): return 10**_L(np.clip(t,45,69.75))   # church to universe, valid 45..69.75 s
SPHERE_D=8.74e26                                     # observable universe, metres
_t=[69.35,69.55,69.75]; _sf=_P(_t+[70.15,70.6,70.95,71.25],[float(np.log10(SPHERE_D)-_L(x)) for x in _t]+[-.85,-1.45,-1.92,np.log10(12/1920)])
def sphere_frac(t):
    """Diameter of the glowing sphere as a fraction of frame width. It falls to a 12/1920 point at 71.25 and holds."""
    t=np.asarray(t,float); return np.where(t<69.75,SPHERE_D/W_large(t),10**_sf(np.clip(t,69.35,71.25)))
def hfov(t):
    """Horizontal lens angle in degrees for bloom, world and vegas (the micro and cosmos parts use W directly)."""
    f=mix(50,70,smooth(t,15,22)); f=mix(f,56,smooth(t,40,45))
    z=2*np.degrees(np.arctan(W_large(t)/2/22.57)); f=np.where((np.asarray(t)>=45)&(np.asarray(t)<52.5),z,f)
    z1=2*np.degrees(np.arctan(W_large(52.5)/2/22.57)); return np.where(np.asarray(t)>=52.5,mix(z1,56,smooth(t,52.5,54.0)),f)
def up_bearing(t): return 35*smooth(t,52.8,54.2)     # compass bearing at the top of frame while looking straight down
CHURCH_ENTRANCE=(-13.7,-15.6)                        # metres east, north of building centre: the point kept at frame centre
CHURCH_LATLON=(36.14498,-115.23897)
# hero petal (13 mm), a separate layer from 11.25 to about 53.5 s: centre x,y as fractions of frame, width as fraction of frame width
_px=_P(*zip((11.25,.5),(12.2,.44),(13.5,.32),(15.5,.30),(18,.36),(20.25,.42),(22.5,.40),(25,.36),(28,.42),(29.5,.47),(31,.42),(33.75,.40),(37.5,.42),(41,.40),(44,.36),(45,.34),(80,.34)))
_py=_P(*zip((11.25,.5),(12.2,.56),(13.5,.64),(15.5,.60),(18,.48),(20.25,.44),(22.5,.55),(25,.60),(28,.56),(29.5,.50),(31,.58),(33.75,.56),(37.5,.58),(41,.60),(44,.76),(45,.84),(80,.84)))
def petal(t):
    """x, y, width of the petal layer, all as fractions of the frame, or None."""
    if t<11.25 or t>53.6: return None
    x=float(_px(t)); y=float(_py(t)); w0=.013/float(W_small(11.25))
    w=mix(w0,.10,float(smooth(t,11.25,13.2))); w=mix(w,.062,float(smooth(t,42,45)))
    if t>=45:                                        # the lens zooms 24 m to 14 m, then we lift away from it
        k=24/float(W_large(min(t,52.5))); x=.5+(x-.5)*k**.5; w*=k
        if t>52.5: r=float(W_large(52.5)/W_large(t))**1.6; w*=r; y=mix(y,.5,1-r); x=mix(x,.5,1-r)
    return x,y,w
# sRGB 0..255 colours that both sides of a join must hit
C=dict(petal=(233,216,224),petal_edge=(226,170,190),throat=(206,110,146),glow=(255,196,170),cloud=(226,232,239),night=(7,9,16),dusk_top=(28,36,66),dusk_low=(226,140,92),street=(255,190,120))
TEXT=[(0.2,3.6,'main','Love made this.'),(15.1,17.9,'place','New Jerusalem Pangyo Temple, South Korea'),(18.2,21.2,'main','Love travels far.'),(34.0,37.0,'place','Las Vegas'),
 (47.6,52.1,'invite','You are invited.'),(48.6,52.1,'address','6720 W Sahara Ave, Las Vegas'),(67.75,70.95,'main','God is love.'),
 (73.5,78.75,'name','World Mission Society Church of God'),(73.5,78.75,'cardaddr','6720 W Sahara Ave, Las Vegas'),(73.5,78.75,'verse','We love because he first loved us.'),(73.5,78.75,'ref','1 Jn 4:19')]
BARS=[('1 NANOMETER',1e-9,'s'),('10 MICROMETERS',1e-5,'s'),('1 CENTIMETER',1e-2,'s'),('10 METERS',10,'temple'),('10,000 KILOMETERS',1e7,'l'),('100,000 LIGHT YEARS',9.461e20,'l')]
CARD_LEFT=True   # ending: text sits in the left 52 percent of frame, the blossom centre rests near x=.74, y=.50
