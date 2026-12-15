"""Single-speaker takes and seekable mouth cues from the conformed dry voice."""
import hashlib
import re
import numpy as np


def bind(lines, shots, cast):
    if len(lines) != len(shots) or not cast:
        raise ValueError('Dialogue needs one take per shot and a cast')
    voices = set()
    for name, actor in cast.items():
        voice = actor.get('voice', '')
        if (not voice or voice in voices or not actor.get('personality', '').strip()
                or not re.fullmatch(r'[+-]\d+%', actor.get('rate', ''))
                or not re.fullmatch('[0-9A-Fa-f]{6}', actor.get('color', ''))):
            raise ValueError(f'Check voice, personality, rate and caption color for {name}')
        voices.add(voice)
    for line, shot in zip(lines, shots):
        who = shot.get('speaker')
        if who not in cast:
            raise ValueError(f'Unknown speaker {who}')
        line.update(speaker=who, voice=cast[who]['voice'], rate=cast[who]['rate'])


def cues(bus, stats, cast):
    # 48 kHz, 30 fps. Zero denotes a listening face. A tiny nonzero
    # aperture keeps the speaking mesh active on bilabial closures.
    rms = np.sqrt(np.mean(bus.reshape(-1, 1600)**2, axis=1))
    tracks = {name: [[0, 0] for _ in rms] for name in cast}
    last = 0
    for take in stats:
        start = round(30*take['start'])
        stop = round(30*(take['start']+take['duration']))
        if not last <= start < stop <= len(rms):
            raise ValueError('Invalid or overlapping dialogue')
        last = stop
        track = tracks[take['speaker']]
        loud = max(.01, np.percentile(rms[start:stop], 90))
        for span in take['spans']:
            for word in span:
                token = word['text'].lower().strip('.,?!')
                a = start + round(word['start']*30)
                b = min(stop, start + round(word['end']*30))
                # English spelling hints, not a phonetic transcription.
                shape = 1 if re.search('oo|ow|ou|ue|^w|^o|^u', token) else (
                    -1 if re.search('ee|ea|ay|i|y$', token) else 0)
                for i in range(a, b):
                    energy = np.mean(rms[max(start,i-1):min(stop,i+2)])
                    opening = min(1., (energy/loud)**.7)
                    if (i==a and token.startswith(('b','p','m'))) or (
                            i==b-1 and token.endswith(('b','p','m'))):
                        opening = 0
                    track[i] = [max(.001, round(float(opening), 3)), shape]
    return dict(audio=hashlib.sha256(bus.astype('<f4').tobytes()).hexdigest(),
                tracks=tracks)


def tighten(audio, words, rate):
    """Remove only quiet interiors of long Edge sentence pauses, before measuring."""
    words = [dict(w) for w in words]
    for i in reversed(range(1, len(words))):
        a = round((words[i-1]['end']+.13)*rate)
        b = round((words[i]['start']-.12)*rate)
        if b-a < .15*rate or b > len(audio) or np.max(abs(audio[a:b])) > .003:
            continue
        audio = np.concatenate((audio[:a], audio[b:]))
        for word in words[i:]:
            for key in ('start','end'):
                word[key] -= (b-a)/rate
    return audio, words
