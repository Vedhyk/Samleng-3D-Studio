"""Seekable, frame-rate-independent movement profiles."""
from math import exp, cos, sin, sqrt


def travel(f, a, b, ramp):
    """Trapezoidal velocity. The first and last ramps each take ramp frames."""
    if b <= a or not 0 < ramp <= (b-a)/2:
        raise ValueError('Travel needs two positive ramps within the interval')
    t = max(0, min(f-a, b-a))
    remain = b-a-t
    if t < ramp:
        return .5*t*t/ramp/(b-a-ramp)
    if remain < ramp:
        return 1-.5*remain*remain/ramp/(b-a-ramp)
    return (t-ramp/2)/(b-a-ramp)


def settle(seconds, rate=18, damping=.72):
    """Unit step response of an underdamped spring, initially at rest."""
    if not 0 < damping < 1 or rate <= 0:
        raise ValueError('Expected positive rate and damping between zero and one')
    t = max(0, seconds)*rate
    w = sqrt(1-damping*damping)
    return 1-exp(-damping*t)*(cos(w*t)+damping/w*sin(w*t))


def blend(a, b, t):
    if len(a) != len(b):
        raise ValueError('Mismatched pose dimensions')
    return tuple(x+(y-x)*t for x,y in zip(a,b))
