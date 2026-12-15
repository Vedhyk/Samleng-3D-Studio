"""Both lanes use one clock, including the extreme slow-motion finish."""
from engine.rolling import RollingPath

RADIUS = .205
DELAY = .2


def path(u, lane):
    return -2+4*u, .65+2.6*(1-u)**(1+lane)


TRACKS = [RollingPath(path(i/2048,lane) for i in range(2049)) for lane in (0,1)]
BLUE, GOLD = (t.finish for t in TRACKS)
MARGIN = GOLD+DELAY-BLUE


def clock(f, e):
    def segment(start, end, a, b):
        u = max(0,min(1,(f-e[start])/(e[end]-e[start])))
        return a+(b-a)*u
    if f < e['line']:
        return segment('tease','line',.08,1.18),0
    if f < e['dive']:
        return segment('race','gold',0,GOLD),0
    if f < e['equal']:
        return segment('dive','why',0,.5),0
    if f < e['reset']:
        return segment('equal','reset',.5,.5+(BLUE-.5)/.79),0
    if f < e['photo']:
        return segment('again','photo',0,1.36),DELAY
    if f < e['close'] or f >= e.get('holdFinish',e['end']+1):
        return segment('photo','blue',1.36,BLUE),DELAY
    return segment('close','end',0,.93),0
