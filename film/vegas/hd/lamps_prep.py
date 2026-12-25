"""Cuts the lamps round the church out of the cosmos part's lamp list, so both parts show the same lights. -> data/night_lamps.npz
Only needed to make that file again: python lamps_prep.py   (after cosmos/prep/lamps.py)"""
import os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', '..')); import spec
L = np.load(os.path.join(H, '..', '..', 'cosmos', 'data', 'lamps.npy')); L = L[(abs(L[:, 0]) < 1150) & (abs(L[:, 1]) < 720)].astype('f8'); b = np.radians(float(spec.up_bearing(60))); c, s = np.cos(b), np.sin(b)
x, y = L[:, 0].copy(), L[:, 1].copy(); L[:, 0] = x*c+y*s+spec.CHURCH_ENTRANCE[0]; L[:, 1] = -x*s+y*c+spec.CHURCH_ENTRANCE[1]      # frame right and up at the join, to east and north
np.savez_compressed(os.path.join(H, '..', 'data', 'night_lamps.npz'), L=L.astype('f4')); print(len(L))
