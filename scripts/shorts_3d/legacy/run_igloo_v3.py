"""48-second Arctic Igloo V3 orchestrator: BrianNeural 3-Act 'What If -> Real-World Twist' script,
Red/Green tilted comic popups, surgical SFX, 2-min rough-cut preview & full 1080p modes."""
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np

os.environ.setdefault('SAMLENG_3D_VOICE', 'en-US-BrianNeural')
os.environ.setdefault('SAMLENG_3D_RATE', '+0%')

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_sound as bs
from contact_sheet import build_contact_sheet

DURATION = 48
FPS = 30
BLENDER = shutil.which('blender') or '/opt/homebrew/bin/blender'
SCENE = HERE / 'build_igloo_v3.py'

# 3-Act V3 Script: ZERO em-dashes, everyday metaphors, concrete numbers, Real-World Twist!
BEATS = [
    (0.0,  3.8,  'Hook',      'What happens if you build|a house out of snow?|Let us test it.'),
    (3.8,  7.4,  'FlatBox',   'Stack snow into a normal box,|but the roof caves right in.'),
    (7.4,  10.8, 'Collapse',  'Flat snow cannot hold|its own weight.'),
    (10.8, 15.2, 'Dome',      'The fix? Curve the blocks|into a spiral dome like an arch.'),
    (15.2, 19.2, 'ColdWind',  'Problem is, icy wind rushes|straight across the floor.'),
    (19.2, 23.4, 'ColdTrap',  'Dig the tunnel lower.|Heavy cold air sinks,|warm air stays up high.'),
    (23.4, 27.2, 'CO2',       'Seal the dome tight.|Only catch? You run out|of air inside.'),
    (27.2, 30.8, 'Vent',      'Poke one tiny hole at the top|so stale air escapes.'),
    (30.8, 34.8, 'IceGlaze',  'Light one warm lantern.|The inside melts, then freezes|into a glass shield.'),
    (34.8, 39.2, 'Twist1',    'And this is real.|Packed snow is 90 percent|trapped air.'),
    (39.2, 43.8, 'Twist2',    'Your body heat alone warms it|60 degrees above the storm.'),
    (43.8, 48.0, 'Payoff',    'Congrats, you just turned|solid ice into a cozy furnace.'),
]

# Tilted Red (Problem) / Green (Fix) Comic Popup Stickers right over the action!
COMIC_POPUPS = [
    (6.2,  8.8,  'CRUSHED!',    '&H003838FF&', -7),
    (12.2, 14.8, 'SNOW ARCH!',  '&H0055FF66&',  6),
    (16.2, 18.8, 'FROZEN!',     '&H003838FF&', -6),
    (20.6, 23.2, 'COLD TRAP!',  '&H0055FF66&',  5),
    (24.4, 26.8, 'NO AIR!',     '&H003838FF&', -7),
    (28.0, 30.5, 'AIR VENT!',   '&H0055FF66&',  6),
    (32.2, 34.6, 'ICE SHIELD!', '&H0055FF66&', -5),
    (36.2, 39.0, '90% AIR!',    '&H0000EAFF&',  5),
    (40.4, 43.4, '+60 DEGREES!','&H0055FF66&', -4),
]

FOLEY_CUES = [
    (0.05, 'levelup'), (7.10, 'boom'), (7.50, 'gravel'), (11.20, 'thump'),
    (14.40, 'levelup'), (15.50, 'whoosh-short'), (17.20, 'whoosh-short'),
    (19.50, 'gravel'), (22.60, 'levelup'), (24.10, 'beep'), (27.40, 'click'),
    (30.00, 'levelup'), (31.20, 'pop'), (32.00, 'pop'), (32.80, 'pop'),
    (34.50, 'levelup'), (43.80, 'levelup'),
]


def synth_boom(rng):
    count = int(0.85 * bs.RATE)
    t = np.arange(count) / bs.RATE
    freq = 90.0 * np.exp(-t * 4.5) + 28.0
    sub = np.sin(2 * np.pi * np.cumsum(freq) / bs.RATE) * np.exp(-t * 4.2)
    crunch = np.convolve(rng.normal(size=count), np.ones(14) / 14, 'same') * np.exp(-t * 7.0)
    return (0.85 * sub + 0.45 * crunch) * np.clip(t * 200, 0, 1)


def synth_beep():
    count = int(0.95 * bs.RATE)
    t = np.arange(count) / bs.RATE
    out = np.zeros(count)
    for start in (0.0, 0.30, 0.60):
        m = (t >= start) & (t < start + 0.14)
        u = t[m] - start
        out[m] = np.sin(2 * np.pi * 1680.0 * u) * np.clip(u * 250, 0, 1) * np.clip((0.14 - u) * 250, 0, 1)
    return out


def synth_levelup():
    count = int(0.55 * bs.RATE)
    t = np.arange(count) / bs.RATE
    out = np.zeros(count)
    for i, freq in enumerate((523.25, 659.25, 783.99, 1046.5)):
        s = i * 0.065
        m = t >= s
        u = t[m] - s
        out[m] += (0.45 * np.sin(2 * np.pi * freq * u) + 0.18 * np.sin(2 * np.pi * freq * 2 * u)) * np.exp(-u * 9.5)
    return out * np.clip(t * 300, 0, 1)


def synth_pop():
    count = int(0.11 * bs.RATE)
    t = np.arange(count) / bs.RATE
    freq = 280.0 + 620.0 * np.exp(-t * 28.0)
    return np.sin(2 * np.pi * np.cumsum(freq) / bs.RATE) * np.exp(-t * 32.0) * np.clip(t * 400, 0, 1)


def append_comic_popups(ass_path):
    txt = ass_path.read_text()
    style = 'Style: Popup,Arial Black,86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H60000000,-1,0,0,0,100,100,2,0,1,8,3,5,40,40,40,1\n'
    txt = txt.replace('[Events]\n', style + '[Events]\n')
    extra = []
    for a, b, label, col, tilt in COMIC_POPUPS:
        tag = f'{{\\pos(540,680)\\frz{tilt}\\c{col}\\fscx30\\fscy30\\t(0,110,\\fscx108\\fscy108)\\t(110,180,\\fscx100\\fscy100)}}'
        extra.append(f'Dialogue: 1,{bs.timestamp(round(a*30))},{bs.timestamp(round(b*30))},Popup,,0,0,0,,{tag}{label}')
    ass_path.write_text(txt + '\n'.join(extra) + '\n')


def build_audio(out_dir):
    beats = [{'start': a, 'end': b, 'stage': st, 'cards': txt.split('|')} for a, b, st, txt in BEATS]
    use_neural = bs.prefetch_neural(beats)
    vo = np.zeros(DURATION * bs.RATE)
    events, slices, stats, voices = [], [], [], set()
    for i, line in enumerate(beats):
        audio, tempo, words, used = bs.say(line, out_dir, i, use_neural)
        voices.add(used)
        start = round(line['start'] * bs.RATE)
        end_idx = min(len(vo), start + len(audio))
        vo[start:end_idx] = audio[:end_idx - start]
        ev, sl = bs.caption_events(line, audio, words)
        events.extend(ev)
        slices.extend(sl)
        stats.append({
            'stage': line['stage'], 'slot': round(line['end'] - line['start'], 2),
            'spoken': round(len(audio) / bs.RATE, 2),
            'breath': round((line['end'] - line['start']) - len(audio) / bs.RATE, 2),
            'tempo': round(tempo, 3),
        })
    bs.captions(out_dir, events, slices)
    append_comic_popups(out_dir / 'captions.ass')
    bed = bs.decode(bs.BANK / 'bgm-upbeat-nocopyright.mp3')
    bed = bs.level(np.resize(bed, len(vo)), -33)
    bed[:4800] *= np.linspace(0, 1, 4800)
    bed[-20000:] *= np.linspace(1, 0, 20000)
    rng = np.random.default_rng(108)
    fx = np.zeros_like(vo)
    for t, name in FOLEY_CUES:
        a = int(t * bs.RATE)
        if name == 'boom': raw, lvl = synth_boom(rng), -25
        elif name == 'beep': raw, lvl = synth_beep(), -30
        elif name == 'levelup': raw, lvl = synth_levelup(), -28
        elif name == 'pop': raw, lvl = synth_pop(), -27
        else: raw, lvl = bs.foley(name, rng), (-31 if name in ('water', 'drain', 'gravel') else -29)
        sample = bs.level(raw, lvl)
        fx[a:a + len(sample)] += sample[:len(fx) - a]
    mix = vo + bed + fx
    bs.save(out_dir / 'mix.wav', mix / max(1, abs(mix).max() * 1.02))
    subprocess.run([
        'ffmpeg', '-loglevel', 'error', '-y', '-i', str(out_dir / 'mix.wav'),
        '-af', 'aresample=192000,acompressor=threshold=0.115:ratio=3:attack=3:release=80:makeup=2,volume=2.35,alimiter=limit=0.77:level=false:latency=1,aresample=48000',
        '-ar', '48000', str(out_dir / 'master.wav'),
    ], check=True)
    report = {'voice': '+'.join(sorted(voices)), 'cards': len(events), 'wordSlices': len(slices), 'beats': stats}
    (out_dir / 'sound.json').write_text(json.dumps(report, indent=2))
    print('AUDIO OK:', report['voice'], 'cards:', report['cards'], 'slices:', report['wordSlices'])
    for r in stats:
        print(f"  {r['stage']:10s} slot={r['slot']:.2f}s spoken={r['spoken']:.2f}s breath={r['breath']:.2f}s tempo={r['tempo']:.3f}")


def render_frames(frames_dir, preview=False):
    frames_dir.mkdir(parents=True, exist_ok=True)
    ranges = [(1, 360), (361, 720), (721, 1080), (1081, 1440)]
    extra = ['--preview'] if preview else []
    def worker(a, b):
        with (frames_dir / f'worker_{a}_{b}.log').open('w') as log:
            subprocess.run(
                [BLENDER, '-b', '-t', '3', '--python-exit-code', '1', '-P', str(SCENE), '--',
                 str(frames_dir), str(a), str(b), *extra],
                check=True, stdout=log, stderr=subprocess.STDOUT,
            )
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for fut in [pool.submit(worker, a, b) for a, b in ranges]:
            fut.result()
    print('RENDER OK:', len(list(frames_dir.glob('frame_*.png'))), 'frames')


def encode_video(out_dir, frames_dir, final_mp4, preview=False):
    final_mp4.parent.mkdir(parents=True, exist_ok=True)
    step, fps = (2, 15) if preview else (1, 30)
    # Flash-forward hook: play last 3.8s (114 frames) glowing igloo FIRST, then chronological build!
    order = [*range(1327, 1441, step), *range(1, 1327, step)]
    with tempfile.TemporaryDirectory(dir=out_dir) as tmp:
        seq = Path(tmp)
        for i, f in enumerate(order):
            src = frames_dir / f'frame_{f:04d}.png'
            if not src.is_file():
                src = frames_dir / f'frame_{max(1, f - 1):04d}.png'
            (seq / f'{i:04d}.png').symlink_to(src.resolve())
        vf = 'scale=1080:1920:flags=lanczos,eq=saturation=1.10:contrast=1.04,ass=captions.ass'
        subprocess.run([
            'ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(fps), '-i', str(seq / '%04d.png'),
            '-i', str(out_dir / 'master.wav'), '-vf', vf,
            '-c:v', 'libx264', '-threads', '6', '-preset', 'veryfast' if preview else 'fast',
            '-crf', '21' if preview else '16', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(final_mp4),
        ], check=True, cwd=out_dir)
    build_contact_sheet(final_mp4, out_dir / 'contact_igloo.jpg', count=16)
    print('ENCODED:', final_mp4)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'preview'
    preview = mode == 'preview'
    out_dir = ROOT / 'tmp' / ('igloo_v3_preview' if preview else 'igloo_v3_final')
    frames_dir = out_dir / 'frames'
    final_mp4 = ROOT / 'promo-video' / 'export' / ('snow-igloo-v3-preview.mp4' if preview else 'snow-igloo-v3-48s.mp4')
    out_dir.mkdir(parents=True, exist_ok=True)
    build_audio(out_dir)
    render_frames(frames_dir, preview=preview)
    encode_video(out_dir, frames_dir, final_mp4, preview=preview)


if __name__ == '__main__':
    main()
