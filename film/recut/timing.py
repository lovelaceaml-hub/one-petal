"""The longer edit uses the old camera times as coordinates, never as display times."""
import numpy as np
from scipy.interpolate import CubicSpline

FPS=24
END=120*FPS
PULL=(2016,2496)
CROSSING=(1008,1128)

# (seconds on new film, old camera frame). Timing is continuous across the clouds.
MARKS=[
    (0,0),(10,240),(11.25,270),(12.75,306),(13.75,330),(15.25,362),
    (18.75,425),(19.9,441),(20.6,455),(23.8,514),(25,540),
    (26.8,557),(28.65,573),(30.36,593),(31.45,606),(32.40,619),
    (34.55,641),(35.80,654),(37.4,672),(38.65,689),(40,701),
    (41.6,712),(42,715),(42.67,720),(43.5,729),(44,734),
    (44.375,737),(45.125,742),(45.80,747),(46.32,752),(47,761),
    (48.5,774),(49.6,783),(50.6,796),(51.7,810),(53.1,836),
    (55.5,881),(58.65,952),(60.7,1003),(62.75,1050),(63.75,1080),
    (65.2,1117),(66.55,1142),(68.85,1187),(72.50,1260),
    (74.40,1290),(76.82,1341),(78.9,1388),(80.6,1420),(83,1469),(84,1488)]
_X,_Y=zip(*MARKS[3:])
_HEAD=CubicSpline(np.array(_X)*FPS,_Y,bc_type=((1,1.),(1,.62)))
# The original blossom comes back from the distant point of light.
_RETURN=CubicSpline([2496,2505,2524,2547,2570,2595,2628,2650,2688],
                    [1710,1712.8,1721,1730,1741,1754,1764,1771,1791],
                    bc_type=((1,.13),(1,.54)))
def source(i):
    """Source position for every frame outside the new galaxy and daytime shots."""
    if i<=306:return float(i)
    if i<=PULL[0]:return float(_HEAD(i))
    if PULL[1]<=i<=2688:return float(_RETURN(i))
    raise ValueError('new camera interval')
def slope(i):
    return float(_HEAD(i,1))
def validate():
    assert all(abs(source(t*FPS)-f)<1e-5 for t,f in MARKS)
    assert np.min(_HEAD(np.arange(306,2017),1))>.18
    assert np.min(_RETURN(np.arange(2496,2689),1))>0
    assert 735<source(44.43*FPS)<source(45.17*FPS)<749
    assert 690<source(39.40*FPS)<715
    assert source(63.75*FPS)==1080
    assert source(CROSSING[0])==715 and source(CROSSING[1])==761
if __name__=='__main__': validate()
