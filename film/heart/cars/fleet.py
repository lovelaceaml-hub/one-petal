"""Contemporary, unmarked vehicle designs for the forecourt. Metres, nose points along +X."""
from typing import NamedTuple
import math
import numpy as np


class Design(NamedTuple):
    # Exterior dimensions exclude mirrors. Roof height is measured from the contact patch.
    length: float
    width: float
    height: float
    track: float
    wheelbase: float
    tyre: float
    waist: float
    hood: float
    windshield: float
    rear_window: float
    rafters: tuple
    rim: int
    pattern: int
    rails: bool
    glass: bool

    @property
    def envelope(self):
        return np.array([.5*self.length+.025, .5*self.width+.152, self.height+.083])


# The long domed roof and short front overhang of the electric models differ from
# the upright gate of the van and the long nose and raked glass of the saloon.
DESIGNS = {
    'lift': Design(4.70, 1.864, 1.447, 1.60, 2.87, .343, .916, .724, 1.16, -1.965, (-1.17, .26), 10, 0, False, True),
    'coupe': Design(4.58, 1.844, 1.412, 1.59, 2.77, .337, .899, .698, 1.015, -1.73, (-1.01, .14), 5, 1, False, False),
    'tour': Design(4.81, 1.877, 1.475, 1.60, 2.85, .345, .956, .777, 1.035, -1.88, (-1.225, .18), 7, 2, False, True),
    'urban': Design(4.32, 1.812, 1.567, 1.57, 2.65, .350, .958, .805, 1.085, -1.995, (-1.546, .34), 8, 3, False, False),
    'utility': Design(4.65, 1.901, 1.704, 1.631, 2.76, .376, 1.030, .883, 1.055, -2.172, (-1.832, .28), 6, 4, True, True),
    'cross': Design(4.73, 1.920, 1.621, 1.642, 2.94, .374, 1.024, .761, 1.28, -2.13, (-1.395, .34), 9, 5, False, True),
    'van': Design(4.96, 1.955, 1.810, 1.673, 3.02, .362, 1.025, .839, 1.465, -2.370, (-2.087, .59), 7, 6, True, False),
    'trail': Design(4.85, 1.948, 1.787, 1.662, 2.865, .389, 1.085, .942, 1.046, -2.280, (-1.975, .412), 5, 7, True, False),
}

# Warm and cool neutrals with a few saturated finishes. Colours below are sRGB.
PALETTE = ('e4e3df', 'f7f6ef', 'b3b7bf', '263447', '81888d', '474f58',
           'eef0f1', '27292c', '972539', 'cbd0d1', '42484b', 'ced6dd',
           '345b7c', '46686c', 'd1cabc', '76432c', 'eee8df', 'ece6dd',
           '1f272e', 'd5dadb', '4b554b', '7b2040', '264269', 'ececea')

# The first row is framed by the doors. In the second row, the sloping hoods face
# the lane so the walkers stay legible. True means the car faces the camera.
FOREGROUND = [
    ('tour', '8b968c', False), ('van', 'eee9de', True), ('lift', '93243a', False),
    ('utility', 'c6bcaa', False), ('cross', '274970', True), ('lift', 'eeeae3', False),
    ('coupe', '3a393b', True), ('urban', '97a595', False), ('tour', '71363d', True),
    ('trail', 'c0c7c9', False), ('utility', '27313b', True), ('lift', 'eeeee7', True),
    ('van', '455666', False), ('cross', 'b4aca0', False),
    ('urban', '3b4a54', True), ('utility', 'c2b19a', False), ('tour', '485a55', True),
    ('cross', '85273c', False), ('lift', '45484d', False), ('van', 'eee9e4', False),
    ('coupe', '3a383d', True), ('trail', '9aa4a7', False), ('urban', '4f574a', True),
]


def arrange(stalls):
    """Fill the existing stalls without occupying the walking paths or lamp bases."""
    rng = np.random.default_rng(4307)
    palette = list(PALETTE)
    weights = [.166, .079, .132, .075, .185, .170, .086, .107]
    placements = []
    for i,(x,y,yaw,row) in enumerate(stalls):
        if i < len(FOREGROUND):
            kind,tint,reverse = FOREGROUND[i]
        else:
            kind = str(rng.choice(list(DESIGNS), p=weights))
            tint = str(rng.choice(palette))
            reverse = rng.random() < (.34 if row in (3,5,6,18) else .65)
        x += float(rng.uniform(-.058,.058))
        y += float(rng.uniform(-.088,.088))
        tilt = float(np.clip(rng.normal(0,1.05),-2.2,2.2))
        # Give the two passages room where they flank the central windows.
        if i in (3,4,7,8):
            x += .082 if i in (4,8) else -.082
            tilt *= .51
        if i == 14:
            x += .144
        if i in (34,38):
            kind = 'urban'
            y += .161 if i == 34 else -.161
        rotation = math.radians(yaw + (180 if reverse else 0) + tilt)
        rgb = np.array(list(bytes.fromhex(tint)))/255.
        col = np.where(rgb<=.04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)
        scale = float(rng.uniform(.965,1.005))
        if row == 0:
            scale = min(.989, scale)
        elif row in (3,4,6):
            scale = min(scale, 4.67/DESIGNS[kind].length)
        placements.append(([float(x),float(y),rotation,kind,scale,row], col))
    return placements
