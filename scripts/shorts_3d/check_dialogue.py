"""Verify speaking and listening turns against the conformed word boundaries."""
from collections import Counter
import json
from pathlib import Path
import sys
from engine.acting import reaction, acting


def check(plan, takes):
    tracks = plan['lip_sync']['tracks']
    shots, cast = plan['shots'], plan['cast']
    if (set(tracks)!=set(cast) or len(takes)!=len(shots)
            or any(len(t)!=plan['frames'] for t in tracks.values())):
        raise ValueError('Incomplete dialogue tracks')
    visible, spoken = Counter(), Counter()
    e = plan['events']
    if min(acting(plan['production']['cover_frame'],e,i).eyes for i in (0,1))<.7:
        raise ValueError('Cover caught a blink')
    for shot,take in zip(shots,takes):
        name = shot['speaker']
        if take['speaker']!=name or take['voice']!=cast[name]['voice'] or take['rate']!=cast[name]['rate']:
            raise ValueError(f'Voice mismatch in {shot["shot"]}')
        if any(plan['cards'][i-1]['speaker']!=name for i in take['ids']):
            raise ValueError('Wrong caption attribution')
        expected = set()
        for span in take['spans']:
            for word in span:
                a,b = (round((take['start']+word[k])*30) for k in ('start','end'))
                expected.update(range(a,min(b,round(30*(take['start']+take['duration'])))))
        opened = []
        for i in range(shot['first']-1, shot['last']):
            moving = {k for k,t in tracks.items() if t[i][0]>0}
            if moving!=({name} if i in expected else set()):
                raise ValueError(f'Unexpected speech pose at frame {i+1}')
            if moving:
                spoken[name]+=1
                if reaction(i+1,e):
                    visible[name]+=1
                opened.append(tracks[name][i][0])
        if not opened or max(opened)-min(opened)<.1:
            raise ValueError(f'Unarticulated take {shot["shot"]}')
    if set(visible)!=set(cast):
        raise ValueError('Missing speaker close-up')
    return dict(takes=len(takes),spokenFrames=spoken,onCameraSpeechFrames=visible,
                audioSha256=plan['lip_sync']['audio'])


if __name__=='__main__':
    folder = Path(sys.argv[1])
    print(json.dumps(check(*(json.loads((folder/f'{name}.json').read_text())
                             for name in ('timings','speech'))), indent=2))
