"""Render local neural speech, active-word captions, construction Foley and the cleared project bed."""
import asyncio
import hashlib
import json
import os
import shutil
import subprocess
import wave
from speech_spans import align_cards
from pathlib import Path
import numpy as np

RATE=48000
EDGE_VOICE=os.environ.get('SAMLENG_3D_VOICE','en-US-AndrewNeural')
EDGE_RATE=os.environ.get('SAMLENG_3D_RATE','+4%')
BREATH_SEC=.12
ROOT=Path(__file__).resolve().parents[2]
BANK=ROOT/Path('promo-video/assets-library/sfx')
CUES={
    'pool':[(.07,'drain'),(1.67,'whoosh-short'),(3.49,'gravel'),(6.11,'gravel'),
            (9.43,'metal'),(11.44,'metal'),(12.88,'thump'),(15.6,'thump'),(18.72,'click'),
            (19.38,'click'),(21.8,'click-soft'),(23.5,'wood'),(25.83,'click'),
            (25.9,'water'),(28.4,'water'),(31.2,'whoosh-short'),(34.4,'click-soft'),(38.7,'water')],
    'cabin':[(.16,'whoosh-short'),(2.0,'gravel'),(3.62,'thump'),(4.75,'metal'),
             (7.23,'wood'),(7.96,'wood'),(10.3,'wood'),(12.53,'wood'),(14.15,'wood'),
             (16.5,'wood'),(18.2,'thump'),(20.2,'wood'),(22.84,'metal'),(25.87,'metal'),
             (28.68,'wood'),(31.84,'click'),(34.14,'wood'),(34.73,'wood'),(35.44,'click-soft')]
}

def decode(file,af='anull'):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(file),'-af',af,
                         '-ar',str(RATE),'-ac','1','-f','f32le','-']),dtype='<f4').copy()

def save(file,x):
    if x.ndim not in (1,2) or (x.ndim==2 and x.shape[1]!=2):
        raise ValueError('Expected mono samples or stereo sample pairs')
    with wave.open(str(file),'wb') as f:
        f.setparams((x.ndim,2,RATE,0,'NONE','not compressed'))
        f.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())

def db(x):
    return float(10*np.log10(1e-12+np.mean(x**2)))

def level(x,target):
    return x*10**((target-db(x))/20)

def _edge_cache(text,voice=None,rate=None):
    cache=ROOT/Path('tmp/complete-builds/edge-neural-v1')
    cache.mkdir(parents=True,exist_ok=True)
    key=hashlib.sha256(f'{voice or EDGE_VOICE}|{rate or EDGE_RATE}|{text}'.encode()).hexdigest()
    return cache/(key+'.mp3'),cache/(key+'.json')

async def _fetch_edge(text,mp3_path,wb_path,voice,rate):
    import edge_tts
    comm=edge_tts.Communicate(text,voice,rate=rate,boundary='WordBoundary')
    chunks,words=[],[]
    async for ch in comm.stream():
        if ch['type']=='audio':
            chunks.append(ch['data'])
        elif ch['type']=='WordBoundary':
            words.append({'text':ch['text'],'start':ch['offset']/1e7,'end':(ch['offset']+ch['duration'])/1e7})
    if not chunks:
        raise RuntimeError('Empty edge_tts audio stream')
    mp3_path.write_bytes(b''.join(chunks))
    wb_path.write_text(json.dumps(words))

def prefetch_neural(beats):
    if os.environ.get('SAMLENG_3D_OFFLINE')=='1':
        return False
    missing=[]
    for line in beats:
        text=' '.join(line['cards'])
        voice,rate=line.get('voice',EDGE_VOICE),line.get('rate',EDGE_RATE)
        mp3,wb=_edge_cache(text,voice,rate)
        if not (mp3.is_file() and mp3.stat().st_size>1024 and wb.is_file()):
            missing.append((text,mp3,wb,voice,rate))
    if not missing:
        return True
    try:
        async def run_all():
            await asyncio.gather(*(_fetch_edge(*job) for job in dict.fromkeys(missing)))
        asyncio.run(run_all())
        return True
    except Exception as exc:
        print(f'Neural voice unavailable: {exc!r}')
        return False

def _pace_speech(raw,line,folder,words=None):
    active=np.flatnonzero(np.abs(raw)>.003)
    if len(active)==0:
        raise ValueError('No speech rendered for '+line['stage'])
    trim_start=max(0,int(active[0])-550)
    audio=raw[trim_start:int(active[-1])+1300]
    if words and line.get('speaker'):
        from dialogue import tighten
        shift = trim_start/RATE
        words = [dict(w,start=max(0,w['start']-shift),end=max(0,w['end']-shift)) for w in words]
        audio,words = tighten(audio,words,RATE)
        trim_start = 0
    room=int(max(.5,line['end']-line['start']-BREATH_SEC)*RATE)
    tempo=max(1.,len(audio)/room)
    if tempo>1.:
        save(folder/'unpaced.wav',audio)
        audio=decode(folder/'unpaced.wav',f'atempo={tempo:.6f}')
    if len(audio)>room+int(.055*RATE):
        raise ValueError('Speech is longer than its slot. Shorten '+line['stage'])
    if words:
        shift=trim_start/RATE
        words=[{'text':w['text'],'start':max(0.,(w['start']-shift)/tempo),
                'end':max(0.,(w['end']-shift)/tempo)} for w in words]
    return level(audio,-19.5),tempo,words

def say(line,folder,index,use_neural=True):
    text=' '.join(line['cards'])
    if use_neural:
        voice,rate=line.get('voice',EDGE_VOICE),line.get('rate',EDGE_RATE)
        mp3,wb=_edge_cache(text,voice,rate)
        if mp3.is_file() and mp3.stat().st_size>1024 and wb.is_file():
            raw=decode(mp3,'highpass=f=68')
            words=json.loads(wb.read_text())
            audio,tempo,words=_pace_speech(raw,line,folder,words)
            return audio,tempo,words,voice
    file=folder/f'phrase-{index}.aiff'
    say_text=' [[slnc 45]] '.join(line['cards'])
    cache=ROOT/Path('tmp/complete-builds/daniel-164')
    cache.mkdir(parents=True,exist_ok=True)
    saved=cache/(hashlib.sha256(say_text.encode()).hexdigest()+'.aiff')
    if saved.is_file():
        shutil.copyfile(saved,file)
    else:
        subprocess.run(['say','-v','Daniel','-r','164','-o',str(file),say_text],check=True)
        if file.stat().st_size>4096: shutil.copyfile(file,saved)
    raw=decode(file,'highpass=f=68')
    audio,tempo,_=_pace_speech(raw,line,folder)
    return audio,tempo,None,'Daniel'

def _split_word_slices(a,b,card,card_words=None):
    tokens=[w['text'] for w in card_words] if card_words else card.split()
    if len(tokens)<=1 or b-a<len(tokens):
        return [(a,b,tokens,0)]
    if card_words and len(card_words)==len(tokens):
        pts=[a]
        for j in range(len(tokens)-1):
            mid=round(card_words[j+1]['start']*30)
            pts.append(min(b-(len(tokens)-j-1),max(pts[-1]+1,mid)))
        pts.append(b)
    else:
        weights=np.array([max(2,len(w)) for w in tokens],dtype=float)
        cum=np.cumsum(weights)[:-1]/weights.sum()
        pts=[a]
        for j,frac in enumerate(cum):
            pts.append(min(b-(len(tokens)-j-1),max(pts[-1]+1,a+round((b-a)*frac))))
        pts.append(b)
    return [(pts[i],pts[i+1],tokens,i) for i in range(len(tokens))]

def caption_events(line,speech,words=None):
    cards=line['cards']
    base=round(line['start']*30)
    end=round(line['end']*30)
    if words:
        try:
            groups=align_cards(cards,words)
        except ValueError as error:
            # Legacy builds may use normalized abbreviations. Never silently guess.
            import warnings
            warnings.warn(f"{line['stage']}: estimated captions: {error}",RuntimeWarning)
            return caption_events(line,speech,None)
        for grp in groups:
            for w in grp:
                w['start']+=line['start']
                w['end']+=line['start']
        points=[base]
        for j in range(len(cards)-1):
            split=round(groups[j+1][0]['start']*30)
            points.append(min(end-(len(cards)-j-1)*6,max(points[-1]+6,split)))
        points.append(end)
        events=[(a,b,c) for a,b,c in zip(points,points[1:],cards)]
        slices=[]
        for (a,b,c),grp in zip(events,groups):
            slices.extend(_split_word_slices(a,b,c,grp))
        return events,slices
    # Fallback: estimate phrase boundaries using nearest low-energy pause.
    weights=np.array([len(c)+2*c.count(' ') for c in cards])
    cells=len(speech)//480
    energy=np.mean(speech[:cells*480].reshape(cells,480)**2,axis=1)
    points=[base]
    for j,total in enumerate(np.cumsum(weights)[:-1]):
        ideal=int(cells*total/weights.sum())
        a,b=max(0,ideal-19),min(cells,ideal+20)
        score=energy[a:b]+.0000002*(np.arange(a,b)-ideal)**2
        split=base+round((a+int(score.argmin()))*.3)
        points.append(min(end-(len(cards)-j-1)*10,max(points[-1]+10,split)))
    points.append(end)
    events=[(a,b,c) for a,b,c in zip(points,points[1:],cards)]
    slices=[]
    for a,b,c in events:
        slices.extend(_split_word_slices(a,b,c))
    return events,slices

def timestamp(frame):
    minutes,cs=divmod(round(frame*100/30),6000)
    return f'{minutes//60}:{minutes%60:02}:{cs//100:02}.{cs%100:02}'


def srt_stamp(frame,fps=30):
    minutes,ms=divmod(round(frame*1000/fps),60000)
    return f'{minutes//60:02}:{minutes%60:02}:{ms//1000:02},{ms%1000:03}'

def captions(folder,events,slices):
    header="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Build,Arial Black,77,&H00FFFFFF,&H00FFFFFF,&H00000000,&H40000000,-1,0,0,0,100,100,0,0,1,6,2,8,100,100,285,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    srt=[]
    for i,(a,b,c) in enumerate(events):
        assert a<b and (not i or a==events[i-1][1])
        times=' --> '.join(srt_stamp(f) for f in (a,b))
        srt.append(f'{i+1}\n{times}\n{c}\n')
    lines=[]
    for i,(a,b,tokens,active) in enumerate(slices):
        assert a<b and (not i or a==slices[i-1][1])
        styled=' '.join((f'{{\\c&H0000EAFF&}}{w}{{\\c&H00FFFFFF&}}' if j==active else w) for j,w in enumerate(tokens))
        lines.append(f'Dialogue: 0,{timestamp(a)},{timestamp(b)},Build,,0,0,0,,{styled}')
    (folder/'captions.ass').write_text(header+'\n'.join(lines)+'\n')
    (folder/'captions.srt').write_text('\n'.join(srt))

def foley(name,rng):
    if name in ('click','click-soft','whoosh-short'):
        return decode(BANK/(name+'.mp3'))
    duration={'gravel':1.35,'wood':.21,'thump':.36,'metal':.26,'drain':1.58,'water':2.45}[name]
    count=int(duration*RATE)
    t=np.arange(count)/RATE
    noise=rng.normal(size=count)
    def blur(n):
        return np.convolve(noise,np.ones(n)/n,'same')
    if name=='gravel':
        audio=blur(7)*np.interp(t,np.linspace(0,duration,185),rng.random(185)**4)
    elif name in ('water','drain'):
        audio=blur(18)-blur(200)
        for _ in range(100):
            a=rng.integers(0,count-2400)
            u=t[:2400]
            audio[a:a+2400]+=.17*np.sin(6.283*u*(rng.uniform(300,1200)+3500*u))*np.exp(-u*86)
        if name=='drain':
            audio=audio[::-1]*np.exp(-t*.8)
    elif name=='metal':
        audio=(blur(3)+.35*np.sin(6.283*1820*t)+.18*np.sin(6.283*3723*t))*np.exp(-t*26)
    else:
        audio=(blur(48)+.25*np.sin(6.283*(104 if name=='thump' else 258)*t))*np.exp(-t*26)
    return audio*np.clip(t*750,0,1)*np.clip((duration-t)*10,0,1)

def produce(plan,folder):
    use_neural=prefetch_neural(plan['beats'])
    vo=np.zeros(40*RATE)
    events,slices,stats,voices=[],[],[],set()
    for i,line in enumerate(plan['beats']):
        audio,tempo,words,used_voice=say(line,folder,i,use_neural)
        voices.add(used_voice)
        start=round(line['start']*RATE)
        vo[start:start+len(audio)]=audio
        beat_events,beat_slices=caption_events(line,audio,words)
        events.extend(beat_events)
        slices.extend(beat_slices)
        stats.append([line['stage'],round(len(audio)/RATE,3),round(tempo,3)])
    captions(folder,events,slices)
    bed=decode(BANK/'bgm-upbeat-nocopyright.mp3')
    if not len(bed): raise ValueError('The project music track is empty.')
    bed=level(np.resize(bed,len(vo)),-33)
    bed[:4800]*=np.linspace(0,1,4800)
    bed[-14400:]*=np.linspace(1,0,14400)
    rng=np.random.default_rng(82)
    fx=np.zeros_like(vo)
    for t,name in CUES[plan['kind']]:
        a=int(t*RATE)
        sample=level(foley(name,rng),-32 if name in ('water','drain','gravel') else -30)
        fx[a:a+len(sample)]+=sample[:len(fx)-a]
    fx[-2200:]*=np.linspace(1,0,2200)
    mix=vo+bed+fx
    save(folder/'mix.wav',mix/max(1,abs(mix).max()*1.02))
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(folder/'mix.wav'),'-af',
                    'aresample=192000,acompressor=threshold=0.115:ratio=3:attack=3:release=80:makeup=2,volume=2.35,alimiter=limit=0.77:level=false:latency=1,aresample=48000','-ar','48000',str(folder/'master.wav')],check=True)
    voice_label='+'.join(sorted(voices))
    report={'voice':voice_label,'events':events,'wordSlices':len(slices),'spokenSecondsAndTempo':stats,
            'effects':CUES[plan['kind']],'rmsBeforeMasterDbfs':dict(voice=db(vo),bed=db(bed),foley=db(fx))}
    (folder/'sound.json').write_text(json.dumps(report,indent=2))
