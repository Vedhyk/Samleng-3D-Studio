"""Observatory wind, rolling resonance and electronic timing lamps."""
import numpy as np
from engine.soundscape import RATE, STEP, band, chime, duck, echoes, pan
from race_clock import TRACKS, clock
import build_sound as bs


def motion(events,lane):
    """Per-frame speed, stereo position and distance. Ignore backwards edit cuts."""
    points = []
    for f in range(1,events['end']+1):
        t,delay = clock(f,events)
        x,_,distance,speed = TRACKS[lane].sample(t-delay*lane)
        points.append((distance,x,speed))
    distance,x,speed = np.array(points).T
    rate = np.diff(distance,append=distance[-1])*30
    # Slow motion drops pitch and volume. Frozen shots have no rolling sound.
    level = np.sqrt(np.clip(rate/6,0,1))
    position = .27*x+(.085 if lane==0 else -.085)
    return level,position,speed,distance


def rolling(events,lane,rng):
    level,position,speed,distance = motion(events,lane)
    frames = np.arange(len(level))*STEP
    samples = np.arange(len(level)*STEP)
    def expand(values):
        return np.interp(samples,frames,values)
    # A faint periodic change in texture follows the arc length of the track.
    texture = 1+.17*np.cos(expand(distance)*2*np.pi/.18)
    rough = band(rng,len(samples),180,1700 if lane else 1150)
    body = band(rng,len(samples),85,430)
    frequency = (170 if lane else 125)+expand(speed)*24
    resonance = np.sin(np.cumsum(frequency)*(2*np.pi/RATE))
    sound = (.31*rough+.63*body+.43*resonance)*texture
    # Never interpolate an upcoming launch back into a held frame.
    envelope = expand(level).reshape(-1,STEP)
    envelope[level==0] = 0
    starts = (level>0)&(np.r_[0,level[:-1]]==0)
    envelope[starts,:240] *= np.linspace(0,1,240)
    bus = pan(sound*envelope.ravel()*.017,expand(position))
    # Timbre changes over the three intermediate supports. Locate each pass
    # between frame samples, excluding resets and time held on the finish.
    track = TRACKS[lane]
    t = np.arange(round(.082*RATE))/RATE
    pulse = np.sin(2*np.pi*(365 if lane else 263)*t)*np.exp(-58*t)
    pulse += .35*np.sin(2*np.pi*815*t)*np.exp(-108*t)
    pulse *= np.minimum(t*900,1)*np.minimum((.082-t)*140,1)
    for quarter in (1,2,3):
        target = track.lengths[(len(track.lengths)-1)*quarter//4]
        for i in np.flatnonzero((distance[:-1]<target)&(distance[1:]>=target)):
            u = (target-distance[i])/(distance[i+1]-distance[i])
            start = round((i+u)*STEP)
            count = min(len(pulse),len(bus)-start)
            bus[start:start+count] += pan(pulse[:count]*.093*level[i],position[i])
    return bus


def mix(events,voice,profile):
    n = len(voice)
    if n != events['end']*STEP:
        raise ValueError('Race clock and audio length disagree')
    rng = np.random.default_rng(1806)
    wind = np.zeros((n,2))
    for side in (-.84,.84):
        gusts = np.interp(np.arange(n),np.linspace(0,n,31),rng.uniform(.45,1,31))
        wind += pan((band(rng,n,85,410)+.09*band(rng,n,410,1250))*gusts*.0027,side)
    roll = sum(rolling(events,i,rng) for i in (0,1))
    bed = (wind+roll)*duck(voice)[:,None]
    cues = np.zeros_like(bed)
    for key,name,gain in profile['impacts']:
        start = (events[key]-1)*STEP
        if key in ('gold','blue'):
            sound = chime(880 if key=='gold' else 659.25,gain)
            pos = .33 if key=='gold' else .09
        else:
            sound = bs.level(bs.foley(name,rng),gain)
            sound = sound[max(0,np.argmax(abs(sound))-240):]
            pos = 0 if key=='bump' else -.29
        size = min(len(sound),n-start)
        cues[start:start+size] += pan(sound[:size],pos)
    output = bed + echoes(cues,[(.048,.15),(.113,.081),(.191,.046)])
    output[:1200] *= np.linspace(0,1,1200)[:,None]
    output[-12000:] *= np.linspace(1,0,12000)[:,None]
    return output
