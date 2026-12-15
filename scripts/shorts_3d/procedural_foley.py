"""Procedural 48kHz stereo Foley SFX synthesizer for Samleng 3D Studio.

Adapted cleanly from explainer-video (MIT) procedural synthesis patterns.
Generates crisp, zero-asset-pack WAV effects when static SFX files are absent.
"""
import argparse
import math
import wave
from pathlib import Path
import numpy as np
from scipy import signal

SR = 48000

TAG_TO_KIND = {
    'whoosh_soft': 'whoosh',
    'whoosh_cutaway': 'whoosh',
    'paper_rustle': 'whoosh',
    'slide_zip': 'whoosh',
    'unzip_fast': 'whoosh',
    'metal_glide': 'whoosh',
    'paper_unfold': 'pop',
    'snicker': 'pop',
    'pop_misalign': 'pop',
    'click_sharp': 'click',
    'click_snap': 'click',
    'click_rapid': 'click',
    'click_confirm': 'click',
    'clack_pair': 'click',
    'key_jingle': 'click',
    'key_clink': 'chime',
    'ui_chime': 'chime',
    'thud_soft': 'sub_drop',
    'thud_lock': 'stamp',
    'snap_hard': 'stamp',
    'dark_synth_hit': 'sub_drop',
    'final_sting': 'sub_drop',
    'music_tense_hit': 'riser',
    'tug_metal': 'glitch',
    'rattle_stuck': 'glitch',
    'crunch_jam': 'glitch',
    'tug_fail': 'glitch',
    'metal_bend': 'glitch',
}


def _stereo_pan(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    angle = (max(-1.0, min(1.0, pan)) + 1.0) * (math.pi / 4.0)
    return np.column_stack((mono * math.cos(angle), mono * math.sin(angle)))


def _soft_clip(audio: np.ndarray, drive: float = 1.4) -> np.ndarray:
    return np.tanh(audio * drive) / math.tanh(drive)


def synth_sfx(kind: str, seed: int = 1, pan: float = 0.0) -> np.ndarray:
    """Synthesize a 48kHz stereo float32 SFX array in [-1, 1]."""
    rng = np.random.default_rng(seed)
    resolved = TAG_TO_KIND.get(kind, kind)

    if resolved == 'whoosh':
        dur = 0.36
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        noise = rng.normal(0, 1, t.size)
        sos = signal.butter(4, [350, 3200], btype='bandpass', fs=SR, output='sos')
        body = signal.sosfilt(sos, noise)
        env = np.sin(math.pi * (t / dur)) ** 1.6
        mono = body * env * 0.65
    elif resolved == 'pop':
        dur = 0.14
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        freq = 540.0 * np.exp(-t * 28.0) + 120.0
        phase = 2.0 * math.pi * np.cumsum(freq) / SR
        env = np.exp(-t * 32.0) * (1.0 - np.exp(-t * 450.0))
        mono = np.sin(phase) * env * 0.75
    elif resolved == 'click':
        dur = 0.055
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        ping = np.sin(2.0 * math.pi * 2400.0 * t) * np.exp(-t * 95.0)
        snap = rng.normal(0, 0.35, t.size) * np.exp(-t * 160.0)
        mono = (ping * 0.6 + snap) * 0.8
    elif resolved == 'sub_drop':
        dur = 0.55
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        freq = 135.0 * np.exp(-t * 5.2) + 38.0
        phase = 2.0 * math.pi * np.cumsum(freq) / SR
        env = np.exp(-t * 4.8) * (1.0 - np.exp(-t * 240.0))
        mono = np.sin(phase) * env * 0.85
    elif resolved == 'stamp':
        dur = 0.24
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        low = np.sin(2.0 * math.pi * 110.0 * np.exp(-t * 12.0) * t) * np.exp(-t * 18.0)
        hit = rng.normal(0, 0.4, t.size) * np.exp(-t * 55.0)
        mono = (low * 0.75 + hit) * 0.82
    elif resolved == 'riser':
        dur = 0.65
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        freq = 220.0 * np.exp(t * 2.2)
        phase = 2.0 * math.pi * np.cumsum(freq) / SR
        env = (t / dur) ** 1.8 * (1.0 - np.exp(-24.0 * (dur - t)))
        mono = np.sin(phase) * env * 0.5
    elif resolved == 'chime':
        dur = 0.48
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        env = np.exp(-t * 7.5) * (1.0 - np.exp(-t * 320.0))
        mono = (0.6 * np.sin(2 * math.pi * 880 * t) + 0.35 * np.sin(2 * math.pi * 1320 * t)) * env * 0.6
    elif resolved == 'glitch':
        dur = 0.20
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        raw = rng.normal(0, 1, t.size)
        step = max(1, int(SR / 3800))
        crushed = np.repeat(raw[::step], step)[:t.size]
        env = np.exp(-t * 14.0) * (1.0 - np.exp(-t * 400.0))
        mono = crushed * env * 0.55
    else:
        dur = 0.08
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        mono = np.sin(2.0 * math.pi * 1200.0 * t) * np.exp(-t * 60.0) * 0.6

    return _soft_clip(_stereo_pan(mono, pan)).astype(np.float32)


def write_wav(path: Path, stereo: np.ndarray) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(stereo * 32767.0, -32767.0, 32767.0).astype(np.int16)
    with wave.open(str(path), 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return path


def main():
    parser = argparse.ArgumentParser(description='Synthesize procedural 48kHz stereo Foley WAV.')
    parser.add_argument('--kind', required=True, help='SFX kind or semantic tag')
    parser.add_argument('--out', required=True, help='Output .wav path')
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--pan', type=float, default=0.0)
    args = parser.parse_args()
    audio = synth_sfx(args.kind, seed=args.seed, pan=args.pan)
    out_path = write_wav(Path(args.out), audio)
    print(str(out_path))


if __name__ == '__main__':
    main()
