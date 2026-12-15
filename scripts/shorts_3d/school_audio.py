"""Short, nonmusical pneumatic releases, tyres and shoe contacts."""
import numpy as np
from build_sound import level,foley

def street(fx,events,rng):
    def noise(f,duration,width,gain):
        n=int(duration*48000)
        raw=np.convolve(rng.normal(size=n),np.hanning(width),'same')
        a=(f-1)*1600
        clip=level(raw,gain)*np.sin(np.linspace(0,np.pi,n))**2
        fx[a:a+n]+=clip[:len(fx)-a]
    def knock(f,gain):
        clip=foley('thump',rng)[:6100]
        a=(f-1)*1600
        fx[a:a+len(clip)]+=level(clip,gain)*np.linspace(1,0,len(clip))
    for f in (1,25,49,73,97,1261,1286,1311,1336,1361,1386):
        noise(f,.64,36,-47)
        if f!=1:
            knock(f+23,-41)
    for event in ('plant','swap'):
        noise(events[event]-60,1.97,24,-41)
        noise(events[event]-54,1.8,241,-40)
    for f in (121,451,683,1420,1610):
        noise(f,2.91,339,-45 if f!=451 else -39)
    for f in range(events['run'],1916,11):
        knock(f,-47)
    return fx
