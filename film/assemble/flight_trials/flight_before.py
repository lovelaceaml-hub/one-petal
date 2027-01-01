"""The flight as it is today: almost one size, almost one place."""
import petal_motion as PM
def state(t): x,y,w=PM.place(t); return dict(x=x,y=y,w=w,pan=0.,tilt=0.,roll=0.)
