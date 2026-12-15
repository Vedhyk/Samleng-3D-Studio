"""Deterministic stereo sound layers at the studio's native 48 kHz."""
import numpy as np

RATE = 48000
STEP = RATE//30


def pan(samples, position):
    """Equal-power, mono-compatible pan. Position ranges from -1 to 1."""
    angle = (np.clip(position,-1,1)+1)*np.pi/4
    return np.column_stack((samples*np.cos(angle),samples*np.sin(angle)))


def band(rng, length, low, high):
    """Noise between two approximate low-pass cutoffs using sliding means."""
    if not 0 < low < high < RATE/2:
        raise ValueError('Invalid frequency range')
    n,m = [max(1,round(.44*RATE/f)) for f in (low,high)]
    sums = np.cumsum(rng.standard_normal(length+n+1))
    def blur(width):
        i = (n-width)//2
        return (sums[i+width:i+width+length]-sums[i:i+length])/width
    noise = blur(m)-blur(n)
    return noise/max(np.sqrt(np.mean(noise**2)),1e-8)


def duck(voice, attenuation=.54):
    """Anticipate speech by 20 ms. Gradually restore the bed in speech gaps."""
    block = RATE//100
    frames = np.pad(voice,(0,-len(voice)%block)).reshape(-1,block)
    rms = np.sqrt(np.mean(frames**2,axis=1))
    active = np.maximum.reduce([np.pad(rms,(0,2))[i:i+len(rms)] for i in range(3)])
    gain = 1.
    levels = []
    for value in active:
        goal = attenuation if value>.011 else 1.
        gain += (goal-gain)*(.62 if goal<gain else .045)
        levels.append(gain)
    return np.interp(np.arange(len(voice)),np.arange(len(levels))*block,levels)


def echoes(stereo, taps):
    """One pass of cross-channel reflections. No feedback or tail extension."""
    result = stereo.copy()
    for delay,gain in taps:
        offset = round(RATE*delay)
        if 0 < offset < len(result):
            result[offset:] += gain*stereo[:-offset,::-1]
    return result


def chime(hz, gain_db):
    t = np.arange(round(RATE*.55))/RATE
    signal = sum(a*np.sin(2*np.pi*hz*r*t)*np.exp(-t*k)
                 for a,r,k in [(1,1,9),(.42,2.01,15),(.17,3.1,26)])
    signal *= np.minimum(t*750,1)*np.minimum((.55-t)*30,1)
    return signal*(10**(gain_db/20)/np.sqrt(np.mean(signal[:STEP*3]**2)))
