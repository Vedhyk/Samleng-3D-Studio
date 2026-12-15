"""Continuous, seekable acting cues for the two spectators. No Blender dependency."""
from dataclasses import dataclass
from math import sin, pi


def fade(f,a,b):
    u = min(1,max(0,(f-a)/(b-a)))
    return u*u*(3-2*u)


def beat(f,a,b,rise=9):
    return fade(f,a,a+rise)*(1-fade(f,b-rise,b))


def reaction(f,e):
    for start,end in [('bet','race'),('shock','dive'),('reset','challenge'),('friends','end')]:
        if e[start]<=f<e[end] or start=='friends' and f==e[end]:
            return start
    return None


@dataclass(frozen=True)
class Expression:
    gaze: float
    tilt: float
    nod: float
    eyes: float
    brow: float
    smile: float
    surprise: float
    lift: float
    bump: float
    rise: float


def acting(f,e,index):
    """Each friend raises their own colour and waits for evidence before celebrating."""
    sign = 1-2*index
    pick = e.get('miaPick' if index else 'kaiPick', e['bet']+5+index*31)
    lift = beat(f,pick,pick+48,12)
    shock = beat(f,e['shock']-3,e['dive']+4,7)
    retry = beat(f,e['reset']-3,e['challenge'],13)
    grin = beat(f,e['friends']-2,e['end']+30,12)
    victory = shock if index else beat(f,e['friends'],e['close']+1,10)
    surprised = shock if not index else beat(f,e['friends']-3,e['friends']+26,7)
    bump = beat(f,e['bump']-21+index*5,e['bump']+23,16)
    look = (beat(f,e['bet']+22,e['race']-12,15)+retry+
            beat(f,e['friends']+9,e['bump']+23,14))
    gaze = .46*sign*look-.18*(1-look)*(1-fade(f,e['bump'],e['bump']+24))
    nod = .08*sin((f-pick)*.14)*lift
    if index:
        nod += .15*sin((f-e['reset']-19)*.30)*beat(f,e['reset']+18,e['challenge'],8)
    eyes = 1.
    for moment in (e['bet']+66,e['shock']+16,
                   e['reset']+36,e['friends']+27,e['bump']+34):
        eyes -= .92*beat(f,moment+index*5-3,moment+index*5+3,3)
    rise = .006*sin(f*.118+index)+.036*victory*sin(pi*(f-(e['shock'] if index else e['friends']))/19)
    return Expression(gaze,sign*(.05+.12*look+.07*surprised),nod-.09*surprised,
                      eyes*(1-.25*victory),.008*lift+.024*surprised+.008*retry,
                      min(1,.35+.38*lift+.63*victory+.54*grin),surprised,
                      max(lift,victory),bump,rise)
