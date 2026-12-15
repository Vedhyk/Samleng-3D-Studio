"""Nonmusical shoreline wash, tyre noise and short pass-bys."""
import numpy as np
import build_sound as bs


def crossing_air(fx,events,rng):
    n=len(fx)
    # Control envelopes in samples at 48 kHz.
    sample=np.arange(n,dtype=np.float32)
    def filtered(size):
        a=rng.standard_normal(n).astype(np.float32)
        total=np.cumsum(a,dtype=np.float64)
        total[size:]-=total[:-size]
        return total.astype(np.float32)/np.sqrt(size)
    wash=filtered(86)-.48*filtered(380)
    envelope=np.interp(sample,np.arange(0,n,19000),rng.uniform(.49,1,1+(n-1)//19000))
    fx+=bs.level(wash,-44)*envelope
    tyre=bs.level(filtered(33)+.54*filtered(177),-35)
    for name,half in [('meet',.77),('entry',1.4),('passage',.83)]:
        center=(events[name]-1)*1600
        width=int(half*48000)
        a,b=max(0,center-width),min(n,center+width)
        distance=(sample[a:b]-center)/width
        fx[a:b]+=tyre[a:b]*(.5+.5*np.cos(np.pi*distance))**1.5
    road=np.interp(sample,[1289*1600,1339*1600,1410*1600,1440*1600],[0,1,1,0])
    fx+=bs.level(filtered(226),-36)*road
    for a,b in [(1109,1289),(1771,1919)]:
        interval=slice((a-1)*1600,b*1600)
        wake=filtered(15)[interval]
        fx[interval]+=bs.level(wake,-41)*np.hanning(len(wake))
    fx[:6800]*=np.linspace(0,1,6800)
    fx[-30000:]*=np.linspace(1,0,30000)
    return fx
