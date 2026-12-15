"""Assemble independently synthesized local neural phrases with exact card starts."""
import hashlib
import json

import numpy as np
import build_sound as bs


def phrase_path(text):
    digest = hashlib.sha256(text.encode()).hexdigest()
    return bs.ROOT/'tmp'/'kokoro-bm_george-v1'/(digest+'.wav')


def assemble(data, out):
    if data['production'].get('caption_mode', 'card') != 'card':
        raise ValueError('Local phrase narration requires card captions')
    track = np.zeros(data['frames']*1600)
    stats = []
    for card in data['cards']:
        text = card['text']
        start = (card['first']-1)*1600
        slot = card['last']*1600-start
        clip = bs.decode(phrase_path(text), 'highpass=f=68')
        if not len(clip) or bs.db(clip) < -55 or len(clip) > slot:
            raise ValueError(f"Check local speech on card {card['id']} ({len(clip)/48000:.2f}s for {slot/48000:.2f}s)")
        clip = bs.level(clip, -19.5)
        clip[:144] *= np.linspace(0, 1, 144)
        clip[-144:] *= np.linspace(1, 0, 144)
        track[start:start+len(clip)] = clip
        card['cps'] = round(len(text)*48000/slot, 2)
        stats.append(dict(voice=bs.EDGE_VOICE, start=start/48000, duration=len(clip)/48000,
                          ids=[card['id']], text=text, timing='phrase'))
    (out/'speech.json').write_text(json.dumps(stats, indent=2))
    return track
