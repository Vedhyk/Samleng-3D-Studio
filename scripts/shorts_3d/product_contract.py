"""Episode-specific production choices. Scene builders remain trusted project code."""
import re
from audit_script import validate_edit
from episode_audio import takes


def validate(data):
    validate_edit(data)
    n=data['frames']
    profile=data['production']
    if not re.fullmatch('[a-z0-9][a-z0-9-]*',profile['slug']):
        raise ValueError('Invalid episode slug')
    for name in ('cover','title','description','question','payoff','environment','camera','materials','physics'):
        if not profile.get(name,'').strip():
            raise ValueError(f'Missing production decision: {name}')
    for field in ('caption_y','cover_y'):
        if field in profile and (type(profile[field])!=int or not 0<=profile[field]<=1700):
            raise ValueError(f'Invalid placement: {field}')
    if type(profile['cover_frame'])!=int or not 1<=profile['cover_frame']<=n:
        raise ValueError('Invalid cover frame')
    if any(not s.get(k,'').strip() for s in data['shots'] for k in ('picture','audio')):
        raise ValueError('Every shot needs action and sound direction')
    if any(type(s[k])!=int for s in data['shots']+data['cards'] for k in ('first','last')):
        raise ValueError('Frames must be integers')
    shots={s['shot']:s for s in data['shots']}
    for c in data['cards']:
        s=shots[c['shot']]
        if c['last']<s['first'] or c['first']>s['last']:
            raise ValueError(f"Caption {c['id']} outside its shot")
        if any(' ' not in line and len(line)>24 for line in c['text'].splitlines()):
            raise ValueError(f"Caption {c['id']} needs an explicit line break for legibility")
        if len(c['text'].splitlines())>2 or max(map(len,c['text'].splitlines()))>45:
            raise ValueError('Rebreak caption for mobile')
    list(takes(data['cards'],data['takes']))
    last=0
    for a,b in data.get('holds',[]):
        if a<=last or any(a<s['first']<=b for s in data['shots']):
            raise ValueError('Overlapping holds or hold across shot boundary')
        last=b
    events=data['events']
    for start,end,x,y,label,color in profile.get('notes',[]):
        first=events.get(start) if isinstance(start,str) else start
        if (type(first)!=int or type(end)!=int or not 1<=first<=end<=n
            or not 0<x<1080 or not 0<y<1920 or not label.strip()
            or not re.fullmatch('[A-Fa-f0-9]{6}',color)):
            raise ValueError(f'Invalid overlay {label}')
    for chain in profile['order']:
        if len(chain)<2 or any(k not in events for k in chain):
            raise ValueError(f'Unknown or incomplete event chain {chain}')
        if any(events[a]>=events[b] for a,b in zip(chain,chain[1:])):
            raise ValueError(f'Impossible event order {chain}')
    if not profile['order'] or not profile['checks']:
        raise ValueError('Specify physical order and critical actions')
    for key,sound,gain in profile['impacts']:
        if key not in events or sound not in ('click','click-soft','metal','thump','wood') or not -60<=gain<=-6:
            raise ValueError(f'Invalid impact {key}')
    for key in profile['checks']:
        if key not in events or not any(k==key for k,_,_ in profile['impacts']):
            raise ValueError(f'Missing mechanical cue: {key}')
    if 'water' in profile:
        start,end=profile['water']
        if events[start]>=events[end]:
            raise ValueError('Water interval must be positive')
    if any(type(f)!=int or not 1<=f<=n for f in profile.get('stills',[])):
        raise ValueError('Invalid editorial still')
    if not re.fullmatch(r'build_[a-z0-9_]+\.py',profile['builder']):
        raise ValueError('Use a project scene builder basename')
    return profile


def review_frames(data):
    p=data['production']
    n=data['frames']
    frames={1,n,p['cover_frame'],*p.get('stills',[])}
    for s in data['shots']:
        frames.update((s['first'],s['last'],(s['first']+s['last'])//2))
    for f in data['events'].values():
        frames.update(i for i in (f-1,f,f+1,f+3) if 1<=i<=n)
    return sorted(frames)


def pages(data):
    frames=review_frames(data)
    return [frames[i:i+12] for i in range(0,len(frames),12)]
