import os; WORK=os.environ.get('ONE_PETAL_WORK','work')+'/'
import math,numpy as np
S=WORK; BASE=722.46
la0,lo0=36.14498,-115.23897; kx=111320*math.cos(math.radians(la0)); ky=110950
def num(a):
    try: a=float(a); return a if a==a else 0.
    except (TypeError,ValueError): return 0.
