"""Speech and sound effects bus. Card and event frames are inclusive and one-based."""
import json
import os
import subprocess
import numpy as np
import build_sound as bs

def takes(cards,groups):
    if [i for group in groups for i in group]!=list(range(1,len(cards)+1)):
        raise ValueError('Takes must cover each card once in order')
    for group in groups:
        cc=[cards[i-1] for i in group]
        yield dict(stage=str(group[0]),start=(cc[0]['first']-1)/30,end=cc[-1]['last']/30,
                   cards=[c['text'].replace('\n',' ') for c in cc],ids=group)


def speech(data,out,groups):
    lines=list(takes(data['cards'],groups))
    if not bs.prefetch_neural(lines):
        raise RuntimeError('Final requires cached or available neural voice and boundaries')
    bus=np.zeros(data['frames']*1600)
    stats=[]
    for i,line in enumerate(lines):
        audio,tempo,words,voice=bs.say(line,out,i,True)
        aligned=bs.align_cards(line['cards'],words)
        if tempo>1.06:
            raise ValueError(f"Take {line['stage']} needs rewriting: {tempo:.3f}x")
        a=round(line['start']*bs.RATE)
        if a+len(audio)>round(line['end']*bs.RATE):
            raise ValueError('Overlapping speech')
        bus[a:a+len(audio)]=audio
        stats.append(dict(voice=voice,start=line['start'],duration=len(audio)/bs.RATE,tempo=tempo,
                          spans=aligned,ids=line['ids']))
        for j,idx in enumerate(line['ids']):
            c=data['cards'][idx-1]
            first=round((line['start']+aligned[j][0]['start'])*30)+1
            if j:
                data['cards'][idx-2]['last']=first-1
            c['first']=first
    for c in data['cards']:
        c['cps']=round(30*len(c['text'])/(c['last']-c['first']+1),2)
    (out/'speech.json').write_text(json.dumps(stats,indent=2))
    return bus


def effects(events,length,profile):
    rng=np.random.default_rng(810)
    # Quiet non-tonal kitchen air under the voice. Fade edges to avoid hard cuts.
    air=np.convolve(rng.standard_normal(length),np.hanning(96),'same')
    fx=bs.level(air,-51)
    fx[:4800]*=np.linspace(0,1,4800)
    fx[-9600:]*=np.linspace(1,0,9600)
    for key,name,gain in profile['impacts']:
        a=(events[key]-1)*1600
        raw=bs.foley(name,rng)
        peak=int(np.argmax(abs(raw)))
        raw=raw[max(0,peak-240):peak+7000]
        raw=raw[:length-a].copy()
        fade=min(480,len(raw))
        raw[-fade:]*=np.linspace(1,0,fade)
        fx[a:a+len(raw)]+=bs.level(raw,gain)
    if 'water' not in profile:
        return fx
    start,end=[(events[k]-1)*1600 for k in profile['water']]
    n=end-start
    bubbles=np.zeros(n)
    for _ in range(1+n//90000):
        sample=bs.foley('water',rng)
        p=_*(len(sample)-19000)
        if p>=n:
            break
        sample*=np.minimum(1,np.minimum(np.arange(len(sample)),np.arange(len(sample))[::-1])/19000)
        bubbles[p:p+len(sample)]+=sample[:n-p]
    fx[start:end]+=bs.level(bubbles,-34)*np.interp(np.arange(n),[0,n*.1,n*.65,n-1],[0,1,.87,0])
    return fx


def meter(path):
    proc=subprocess.run(['ffmpeg','-nostats','-i',str(path),'-vn','-af',
                        'loudnorm=I=-13.2:TP=-1.5:LRA=5:print_format=json','-f','null','-'],
                        capture_output=True,text=True,check=True)
    report=json.loads(proc.stderr[proc.stderr.rindex('{'):proc.stderr.rindex('}')+1])
    return {k:float(report['input_'+k]) for k in ('i','tp','lra')}


def master(vo,fx,out):
    mix=vo+fx
    bs.save(out/'mix.wav',mix/max(1,abs(mix).max()*1.02))
    gain=2.
    for _ in range(9):
        filters=('aresample=192000,acompressor=threshold=0.115:ratio=3:attack=3:release=80:makeup=2,'
                 f'volume={gain},alimiter=limit=0.76:level=false:latency=1,aresample=48000')
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(out/'mix.wav'),'-af',filters,
                        '-ar','48000',str(out/'master.wav')],check=True)
        result=meter(out/'master.wav')
        if abs(result['i']+13.2)<.2 and result['tp']<=-1.2:
            return result
        gain*=10**((-13.2-result['i'])/20)
    raise RuntimeError(result)
