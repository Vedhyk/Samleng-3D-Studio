"""Speech and sound effects bus. Card and event frames are inclusive and one-based."""
import json
import os
import subprocess
from pathlib import Path
import numpy as np
import build_sound as bs

def takes(cards,groups):
    if [i for group in groups for i in group]!=list(range(1,len(cards)+1)):
        raise ValueError('Takes must cover each card once in order')
    for group in groups:
        cc=[cards[i-1] for i in group]
        yield dict(stage=str(group[0]),start=(cc[0]['first']-1)/30,end=cc[-1]['last']/30,
                   cards=[c['text'].replace('\n',' ') for c in cc],ids=group)


def micro_fade(audio, fade_samples=144):
    """Apply 3ms (144 samples @ 48kHz) linear fade-in/out to prevent boundary clicks."""
    out = audio.copy()
    n = min(fade_samples, len(out) // 2)
    if n > 0:
        ramp = np.linspace(0.0, 1.0, n, dtype=out.dtype)
        out[:n] *= ramp
        out[-n:] *= ramp[::-1]
    return out


def speech(data,out,groups):
    if 'cast' not in data and bs.EDGE_VOICE == 'Kokoro-bm_george':
        from local_narration import assemble
        return assemble(data, out)
    lines=list(takes(data['cards'],groups))
    if 'cast' in data:
        import dialogue
        dialogue.bind(lines, data['shots'], data['cast'])
        for line,shot in zip(lines,data['shots']):
            if any(data['cards'][j-1]['shot']!=shot['shot'] for j in line['ids']):
                raise ValueError('Dialogue take crosses a shot boundary')
    if not bs.prefetch_neural(lines):
        raise RuntimeError('Final requires cached or available neural voice and boundaries')
    bus=np.zeros(data['frames']*1600)
    stats=[]
    for i,line in enumerate(lines):
        audio,tempo,words,voice=bs.say(line,out,i,True)
        aligned=bs.align_cards(line['cards'],words)
        if tempo>1.12:
            raise ValueError(f"Take {line['stage']} needs rewriting: {tempo:.3f}x")
        a=round(line['start']*bs.RATE)
        if a+len(audio)>round(line['end']*bs.RATE):
            raise ValueError('Overlapping speech')
        bus[a:a+len(audio)]=micro_fade(audio)
        stats.append(dict(voice=voice,start=line['start'],duration=len(audio)/bs.RATE,tempo=tempo,
                          spans=aligned,ids=line['ids']))
        if 'cast' in data:
            if voice!=line['voice']:
                raise ValueError('Dialogue voice fallback')
            stats[-1].update(speaker=line['speaker'],rate=line['rate'])
        for j,idx in enumerate(line['ids']):
            c=data['cards'][idx-1]
            first=round((line['start']+aligned[j][0]['start'])*30)+1
            if j:
                data['cards'][idx-2]['last']=first-1
            c['first']=first
            if 'cast' in data:
                c['speaker']=line['speaker']
    if 'cast' in data:
        sync=dialogue.cues(bus,stats,data['cast'])
        if data.setdefault('lip_sync',sync)!=sync:
            raise ValueError('Dialogue audio or timing changed. Replan speech.')
    for c in data['cards']:
        c['cps']=round(30*len(c['text'])/(c['last']-c['first']+1),2)
    (out/'speech.json').write_text(json.dumps(stats,indent=2))
    return bus


def _mix_impact(fx, sample_idx, name, gain, length, rng):
    """Mix one Foley impact into `fx` at `sample_idx` with edge fade and subtle gain jitter."""
    a = max(0, int(sample_idx))
    if a >= length:
        return
    raw = bs.foley(name, rng)
    peak = int(np.argmax(abs(raw)))
    raw = raw[max(0, peak - 240):peak + 7000]
    raw = raw[:length - a].copy()
    if len(raw) == 0:
        return
    fade = min(480, len(raw))
    raw[-fade:] *= np.linspace(1, 0, fade)
    jitter_db = float(rng.uniform(-0.8, 0.8))
    fx[a:a + len(raw)] += bs.level(raw, gain + jitter_db)


def effects(events,length,profile,reveal_path=None,voice=None):
    if profile.get('ambience')=='summit':
        from summit_sound import mix
        if voice is None or len(voice)!=length:
            raise ValueError('Summit requires a matching narration bus')
        return mix(events,voice,profile)
    rng=np.random.default_rng(810)
    # Quiet non-tonal kitchen air under the voice. Fade edges to avoid hard cuts.
    air=np.convolve(rng.standard_normal(length),np.hanning(96),'same')
    fx=bs.level(air,-51)
    fx[:4800]*=np.linspace(0,1,4800)
    fx[-9600:]*=np.linspace(1,0,9600)
    for key,name,gain in profile['impacts']:
        _mix_impact(fx,(events[key]-1)*1600,name,gain,length,rng)
    if reveal_path is not None and Path(reveal_path).is_file():
        reveal_data=json.loads(Path(reveal_path).read_text())
        for at_sec,name,gain in reveal_data.get('impacts',[]):
            _mix_impact(fx,round(float(at_sec)*bs.RATE),name,float(gain),length,rng)
    for at_sec,name,gain in profile.get('reveal_impacts',[]):
        _mix_impact(fx,round(float(at_sec)*bs.RATE),name,float(gain),length,rng)
    if profile.get('ambience')=='school_move':
        from school_audio import street
        return street(fx,events,rng)
    if profile.get('ambience')=='veluwemeer':
        from lake_sound import crossing_air
        return crossing_air(fx,events,rng)
    if profile.get('ambience')=='jewel_vortex':
        from jewel_sound import jewel_air
        return jewel_air(fx,events,rng)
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
    fx[start:end]+=bs.level(bubbles,profile.get('water_db',-34))*np.interp(np.arange(n),[0,n*.1,n*.65,n-1],[0,1,.87,0])
    return fx


def meter(path):
    proc=subprocess.run(['ffmpeg','-nostats','-i',str(path),'-vn','-af',
                        'loudnorm=I=-13.2:TP=-1.5:LRA=5:print_format=json','-f','null','-'],
                        capture_output=True,text=True,check=True)
    report=json.loads(proc.stderr[proc.stderr.rindex('{'):proc.stderr.rindex('}')+1])
    return {k:float(report['input_'+k]) for k in ('i','tp','lra')}


def bgm_bed(vo, length, profile):
    """Build a low-passed, voiceover-ducked BGM bed when enabled and available."""
    if not profile.get('music', True):
        return None
    bgm_path = bs.BANK / 'bgm-upbeat-nocopyright.mp3'
    if not bgm_path.is_file():
        return None
    raw = bs.decode(bgm_path, 'lowpass=f=2200')
    if len(raw) == 0:
        return None
    reps = int(np.ceil(length / len(raw)))
    bed = np.tile(raw, reps)[:length].copy()
    bed = bs.level(bed, float(profile.get('bgm_db', -27.0)))
    # Smooth VO-driven sidechain ducking (~6 dB attenuation while speech is active)
    block = 2400
    n_blocks = int(np.ceil(length / block))
    padded = np.zeros(n_blocks * block, dtype=np.float32)
    padded[:length] = np.abs(vo[:length])
    rms = np.sqrt(np.mean(padded.reshape(n_blocks, block) ** 2, axis=1))
    active = (rms > 0.012).astype(np.float32)
    env = np.empty(n_blocks, dtype=np.float32)
    cur = 1.0
    for i, a in enumerate(active):
        target = 0.48 if a > 0.5 else 1.0
        cur += (target - cur) * (0.45 if target < cur else 0.14)
        env[i] = cur
    gain = np.interp(np.arange(length), np.arange(n_blocks) * block, env)
    bed *= gain
    fade_in = min(7200, length // 4)
    fade_out = min(48000, length // 2)
    if fade_in > 0:
        bed[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    if fade_out > 0:
        bed[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)
    return bed


def master(vo, fx, out, bgm=None):
    if fx.ndim==2:
        vo = vo[:,None]
        if bgm is not None and bgm.ndim==1:
            bgm = bgm[:,None]
    mix = vo + fx + (bgm if bgm is not None else 0.0)
    bs.save(out/'mix.wav',mix/max(1,abs(mix).max()*1.02))
    gain=2.
    for _ in range(18):
        filters=('aresample=192000,'
                 'equalizer=f=240:t=q:w=1.2:g=-1.5,'
                 'equalizer=f=3200:t=q:w=1.2:g=1.5,'
                 'acompressor=threshold=0.115:ratio=3:attack=3:release=80:makeup=2,'
                 f'volume={gain},alimiter=limit=0.76:level=false:latency=1,aresample=48000')
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(out/'mix.wav'),'-af',filters,
                        '-ar','48000',str(out/'master.wav')],check=True)
        result=meter(out/'master.wav')
        if abs(result['i']+13.2)<.2 and result['tp']<=-1.2:
            return result
        gain*=10**((-13.2-result['i'])/20)
    raise RuntimeError(result)
