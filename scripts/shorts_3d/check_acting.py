"""Check a two-shot race edit against conformed speech and decoded motion evidence."""
import argparse
from collections import Counter
import json
from pathlib import Path
from engine.acting import reaction


def breath_gap(takes,at):
    words = [(take['start']+w['start'],take['start']+w['end'])
             for take in takes for card in take['spans'] for w in card]
    if any(start<=at<=end for start,end in words):
        raise ValueError('Gesture cue overlaps narration')
    before = max(end for _,end in words if end<at)
    after = min(start for start,_ in words if start>at)
    if min(at-before,after-at)<.06:
        raise ValueError('Allow at least 60 ms between the contact and narration')
    return dict(beforeMs=round(1000*(at-before)),afterMs=round(1000*(after-at)))


def check(folder):
    def read(name):
        return json.loads((folder/f'{name}.json').read_text())
    return verify(read('timings'),read('speech'),read('motion_proof'),read('audit'))


def verify(plan,speech,motion,audit):
    e = plan['events']
    cues = {}
    for event,shot in [('gold','shock'),('blue','friends'),('bump','friends')]:
        proof = motion[event]
        if proof['frame']!=e[event] or proof['displacementPx']<=0:
            raise ValueError(f'Check landmark timing for {event}')
        for f in range(proof['before'],proof['after']+1):
            if reaction(f,e)!=('friends' if event=='bump' else None):
                raise ValueError(f'Unexpected camera during {event} at frame {f}')
        change = audit['events'][event]['roiDelta']
        if change<1:
            raise ValueError(f'Insufficient pixel change for {event}')
        cues[event] = dict(frame=e[event],object=proof['object'],
                           displacementPx=proof['displacementPx'],roiDelta=change)
        if event!='bump':
            if e[shot]<=e[event]:
                raise ValueError('Reaction anticipates finish')
            cues[event]['reactionFrame'] = e[shot]
    counts = Counter(reaction(f,e) or 'race' for f in range(1,plan['frames']+1))
    return dict(framesByView=dict(counts),cues=cues,
                contactGap=breath_gap(speech,(e['bump']-1)/plan['fps']))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    print(json.dumps(check(parser.parse_args().folder),indent=2))
