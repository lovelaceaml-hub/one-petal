"""Writes ../temple_scale.json: how many metres the picture is wide at the gate of the temple, from 14.9 to 18.3 s. film/assemble/assemble.py draws the bar "10 METERS" with it. Run again if the lens path in bloom.py changes: python scale.py"""
import os, sys, json, math, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + '/..', H + '/../..']
import bloom as B
GATE = np.array([.2, -.3, 7.]); t = np.round(np.arange(14.9, 18.3001, .05), 3); w = []
for x in t: p, R, U, F, hf = B.pose(x)[:5]; w.append(round(2 * math.tan(math.radians(hf) / 2) * float((GATE - p) @ F), 3))
json.dump(dict(t=t.tolist(), frame_width_m=w, note='width of the picture in metres in the plane of the gate, made by temple/scale.py'), open(H + '/../temple_scale.json', 'w')); print(w[0], w[-1])
