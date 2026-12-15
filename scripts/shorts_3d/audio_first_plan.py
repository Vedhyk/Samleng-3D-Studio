"""Audio-first timeline builder for 3D Shorts: derives shot and card frames from measured speech."""
import math


def build_audio_first_timeline(
    segments,
    fps=30,
    lead_in_sec=0.30,
    inter_gap_sec=0.15,
    outro_tail_sec=0.80,
):
    """Build frame-accurate shots, cards, and takes from measured speech segments.

    Each segment dict requires:
      - shot: str (shot name)
      - cards: list[dict] with {'text': str, 'duration_sec': float}
    Optional per-segment keys:
      - lead_in_sec: float override before first card in this shot
      - tail_sec: float override after last card in this shot
      - picture: str, audio: str
    """
    if not segments:
        raise ValueError('segments must be non-empty')

    cursor = 1
    shots = []
    cards = []
    takes = []
    card_id = 1
    lead_frames = max(1, round(lead_in_sec * fps))
    gap_frames = max(1, round(inter_gap_sec * fps))
    outro_frames = max(1, round(outro_tail_sec * fps))

    for idx, seg in enumerate(segments):
        shot_name = seg['shot']
        seg_cards = seg.get('cards') or []
        if not seg_cards:
            raise ValueError(f'Segment {shot_name} requires at least one card')

        shot_first = cursor
        pre = max(0, round(seg.get('lead_in_sec', lead_in_sec) * fps)) if idx > 0 or 'lead_in_sec' in seg else lead_frames
        c_cursor = shot_first + pre
        take_ids = []

        for c_idx, c in enumerate(seg_cards):
            dur_frames = max(12, math.ceil(float(c['duration_sec']) * fps))
            c_first = c_cursor
            c_last = c_first + dur_frames - 1
            cards.append({
                'id': card_id,
                'shot': shot_name,
                'first': c_first,
                'last': c_last,
                'text': c['text'],
            })
            take_ids.append(card_id)
            card_id += 1
            c_cursor = c_last + (2 if c_idx + 1 < len(seg_cards) else 1)

        is_last = idx == len(segments) - 1
        default_tail = outro_frames if is_last else gap_frames
        tail = max(1, round(seg.get('tail_sec', default_tail / fps) * fps))
        shot_last = c_cursor + tail - 1

        shots.append({
            'shot': shot_name,
            'first': shot_first,
            'last': shot_last,
            'picture': seg.get('picture', ''),
            'audio': seg.get('audio', ''),
        })
        takes.append(take_ids)
        cursor = shot_last + 1

    return {
        'fps': fps,
        'frames': cursor - 1,
        'shots': shots,
        'cards': cards,
        'takes': takes,
    }


def measure_groups(segments, cast=None):
    """Measure the same grouped Edge takes used by episode_audio, without slot compression."""
    import build_sound as bs
    from speech_spans import align_cards
    from tempfile import TemporaryDirectory
    from pathlib import Path
    lines = [dict(cards=[c['text'].replace('\n', ' ') for c in s['cards']],
                  stage=s['shot'], start=0, end=3600) for s in segments]
    if cast is not None:
        from dialogue import bind
        bind(lines, segments, cast)
    if not bs.prefetch_neural(lines):
        raise RuntimeError('Audio-first planning needs Edge speech and word boundaries')
    measured = []
    with TemporaryDirectory(dir=bs.ROOT/'tmp') as work:
        for idx, line in enumerate(lines):
            audio, _, words, _ = bs.say(line, Path(work), idx, True)
            spans = align_cards(line['cards'], words)
            measured.append((len(audio)/bs.RATE, [span[0]['start'] for span in spans]))
    return measured


def compile_story(source, measured):
    """One continuous spoken take per segment. Resolve visual cues after recording."""
    from copy import deepcopy
    data = deepcopy(source)
    segments = data.pop('segments')
    if len(measured) != len(segments) or not segments:
        raise ValueError('Expected one recording per segment')
    fps = 30
    cursor = 1
    shots, cards, takes = [], [], []
    for i, (segment, (seconds, offsets)) in enumerate(zip(segments, measured)):
        lines = segment.pop('cards')
        if not lines or len(offsets) != len(lines) or seconds <= 0:
            raise ValueError('Invalid measured card boundaries')
        # Leave room for the final breath reserved by build_sound._pace_speech.
        pre = 4 if i == 0 else 0
        start = cursor + pre
        stop = start + math.ceil(seconds*fps) + 4 - 1
        final = i == len(segments)-1
        pause = float(segment.pop('pause_sec', .25))
        if not .14 <= pause <= 10:
            raise ValueError('pause_sec must be 0.14–10 seconds')
        last = stop + (20 if final else round(pause*fps)-4)
        ids = []
        for j, line in enumerate(lines):
            first = start if not j else start + round(offsets[j]*fps)
            if j:
                cards[-1]['last'] = first-1
            ids.append(len(cards)+1)
            cards.append(dict(id=ids[-1], shot=segment['shot'], first=first, last=stop,
                              text=line['text']))
        shots.append(dict(segment, first=cursor, last=last))
        takes.append(ids)
        cursor = last+1
    data.update(story_version=1, fps=fps, frames=cursor-1, shots=shots, cards=cards, takes=takes)
    by_name = {s['shot']: s for s in shots}

    def frame(anchor):
        if type(anchor) is int:
            return anchor
        name, fraction = anchor.rsplit('@', 1)
        shot = by_name[name]
        amount = float(fraction)
        if not 0 <= amount <= 1:
            raise ValueError(f'Invalid shot position {anchor}')
        return shot['first'] + round((shot['last']-shot['first'])*amount)

    data['events'] = {k: frame(v) for k, v in data['events'].items()}
    data['holds'] = [[frame(a), frame(b)] for a,b in data.get('holds', [])]
    profile = data['production']
    profile['cover_frame'] = frame(profile['cover_frame'])
    profile['stills'] = [frame(v) for v in profile.get('stills', [])]
    for note in profile.get('notes', []):
        if note[0] not in data['events']:
            note[0] = frame(note[0])
        note[1] = frame(note[1])
    return data


def plan_speech(path, target):
    import json
    import os
    import shutil
    import build_sound as bs
    from audit_script import audit_v5_plan
    from creative_director import validate_creative_brief
    from product_contract import validate
    src = json.loads(path.read_text())
    from audience_plan import apply_opening
    apply_opening(src)
    validate_creative_brief(src['creative_brief'])
    motion = path.with_suffix('.motion.json')
    dest = target.with_suffix('.motion.json')
    if target.suffix != '.json' or target.exists() or dest.exists() or not motion.is_file():
        raise ValueError('Provide a source motion file and a new .json output name')
    bs.EDGE_VOICE = os.getenv('SAMLENG_3D_VOICE', 'en-US-BrianNeural')
    bs.EDGE_RATE = os.getenv('SAMLENG_3D_RATE', '+4%')
    if 'cast' not in src and bs.EDGE_VOICE == 'Kokoro-bm_george':
        raise ValueError('Speech planning requires an Edge voice with word boundaries')
    (bs.ROOT/'tmp').mkdir(exist_ok=True)
    data = compile_story(src, measure_groups(src['segments'], src.get('cast')))
    if 'cast' in src:
        from copy import deepcopy
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from episode_audio import speech
        probe = deepcopy(data)
        with TemporaryDirectory(dir=bs.ROOT/'tmp') as work:
            speech(probe, Path(work), probe['takes'])
        data['lip_sync'] = probe['lip_sync']
    else:
        data['planned_voice'] = dict(voice=bs.EDGE_VOICE, rate=bs.EDGE_RATE)
    validate(data)
    audit = audit_v5_plan(data)
    if not audit['ok']:
        raise ValueError(audit['issues'])
    target.parent.mkdir(parents=True, exist_ok=True)
    # Keep generated plans readable without expanding every scalar onto its own line.
    with target.open('x') as f:
        f.write('{\n' + ',\n'.join(json.dumps(k) + ': ' + json.dumps(v, ensure_ascii=False)
                                     for k, v in data.items()) + '\n}\n')
    shutil.copyfile(motion, dest)
    print(f"Planned {len(data['takes'])} takes, {audit['dur']}s. Review motion windows in {dest}")
