"""48-second Bunker V2 Level 3 orchestrator: BrianNeural dry-humor script (zero em-dashes,
1.000x natural pace), surgical SFX (collapse thud + CO2 alarm beeps), preview & 1080p modes."""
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
FRAMES = DURATION * FPS
BLENDER = shutil.which('blender') or '/opt/homebrew/bin/blender'
SCENE = HERE / 'build_bunker_v2.py'

# 48s timeline: ZERO em-dashes, dry-humor engineering, calm unhurried ending (all beats ~1.000x)
BEATS = [
    (0.0,  2.0,  'Hook',       'There is a secret bunker|under this lawn.'),
    (2.0,  5.8,  'Flood',      'Bury a concrete box in your yard.|Congrats, you built a swimming pool.'),
    (5.8,  9.2,  'Seepage',    'Groundwater pushes straight through|unsealed concrete walls.'),
    (9.2,  13.0, 'Membrane',   'Dump gravel first,|then wrap the pit in black membrane.'),
    (13.0, 16.6, 'SoilLoad',   'Works great, until you pile|six feet of dirt back on top.'),
    (16.6, 20.4, 'Collapse',   'Problem is, that dirt weighs 40 tons.|Your bunker becomes a flat pancake.'),
    (20.4, 24.4, 'SteelVault', 'The fix? Pour 12 inch walls,|then lock in heavy steel beams.'),
    (24.4, 27.2, 'Rebar',      'Cross them with rebar|and cast a solid vault.'),
    (27.2, 31.4, 'CO2Fog',     'Seal the hatch. Awesome.|Only catch? You run out of air|before breakfast.'),
    (31.4, 35.4, 'Snorkels',   'Hide orange and blue vents|tied to an NBC air scrubber.'),
    (35.4, 39.2, 'Interior',   'Drop cedar planks, a real sofa,|shelves, and survival gear.'),
    (39.2, 42.2, 'Glass',      'In Switzerland, over 360,000|real bunkers hide like this.'),
    (42.2, 45.0, 'Camo',       'Roll live grass over top.|Completely invisible.'),
    (45.0, 48.0, 'Payoff',     'Congrats, apocalypse ready.|Neighbors just see a lawn.'),
]

FOLEY_CUES = [
    (0.05, 'levelup'), (2.05, 'water'), (5.80, 'drain'), (9.20, 'gravel'),
    (12.20, 'levelup'), (13.00, 'whoosh-short'), (16.40, 'boom'), (16.95, 'gravel'),
    (20.40, 'thump'), (22.20, 'metal'), (24.40, 'metal'), (26.50, 'levelup'),
    (27.15, 'click'), (27.70, 'beep'), (31.40, 'click'), (34.60, 'levelup'),
    (35.50, 'pop'), (36.30, 'pop'), (37.10, 'pop'), (39.30, 'click-soft'),
    (42.30, 'gravel'), (45.00, 'levelup'),
]

HUD_LEVELS = [
    (0.0,  2.0,  'LV.5 HIDDEN BUNKER', '&H0055FF88&'),
    (2.0,  9.2,  'LV.1 MUD PIT',       '&H004466FF&'),
    (9.2,  20.4, 'LV.2 WATERPROOF',    '&H0000D4FF&'),
    (20.4, 31.4, 'LV.3 STEEL VAULT',   '&H0000EAFF&'),
    (31.4, 42.2, 'LV.4 CLEAN AIR',     '&H00FFF044&'),
    (42.2, 48.0, 'LV.5 HIDDEN BUNKER', '&H0055FF88&'),
]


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


def append_hud_to_ass(ass_path):
    txt = ass_path.read_text()
    hud_style = 'Style: Hud,Arial Black,44,&H00FFFFFF,&H00FFFFFF,&H00000000,&HB012161E,-1,0,0,0,100,100,1.5,0,3,12,0,8,40,40,145,1\n'
    txt = txt.replace('[Events]\n', hud_style + '[Events]\n')
    extra = []
    for a, b, label, col in HUD_LEVELS:
        extra.append(f'Dialogue: 1,{bs.timestamp(round(a*30))},{bs.timestamp(round(b*30))},Hud,,0,0,0,,{{\\c{col}}}{label}')
    ass_path.write_text(txt + '\n'.join(extra) + '\n')


def synth_boom(rng):
    count = int(0.85 * bs.RATE)
    t = np.arange(count) / bs.RATE
    freq = 92.0 * np.exp(-t * 4.5) + 30.0
    sub = np.sin(2 * np.pi * np.cumsum(freq) / bs.RATE) * np.exp(-t * 4.2)
    crunch = np.convolve(rng.normal(size=count), np.ones(14) / 14, 'same') * np.exp(-t * 7.0)
    return (0.85 * sub + 0.45 * crunch) * np.clip(t * 200, 0, 1)


def synth_beep():
    count = int(0.95 * bs.RATE)
    t = np.arange(count) / bs.RATE
    out = np.zeros(count)
    for start in (0.0, 0.30, 0.60):
        mask = (t >= start) & (t < start + 0.14)
        u = t[mask] - start
        out[mask] = np.sin(2 * np.pi * 1680.0 * u) * np.clip(u * 250, 0, 1) * np.clip((0.14 - u) * 250, 0, 1)
    return out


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
            'stage': line['stage'],
            'slot': round(line['end'] - line['start'], 2),
            'spoken': round(len(audio) / bs.RATE, 2),
            'breath': round((line['end'] - line['start']) - len(audio) / bs.RATE, 2),
            'tempo': round(tempo, 3),
        })
    bs.captions(out_dir, events, slices)
    append_hud_to_ass(out_dir / 'captions.ass')
    bed = bs.decode(bs.BANK / 'bgm-upbeat-nocopyright.mp3')
    bed = bs.level(np.resize(bed, len(vo)), -33)
    bed[:4800] *= np.linspace(0, 1, 4800)
    bed[-20000:] *= np.linspace(1, 0, 20000)
    rng = np.random.default_rng(77)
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
        print(f"  {r['stage']:11s} slot={r['slot']:.2f}s spoken={r['spoken']:.2f}s breath={r['breath']:.2f}s tempo={r['tempo']:.3f}")


def render_frames(frames_dir, preview=False):
    frames_dir.mkdir(parents=True, exist_ok=True)
    ranges = [(1, 360), (361, 720), (721, 1080), (1081, 1440)]
    extra = ['--preview'] if preview else []
    def worker(a, b):
        log_path = frames_dir / f'worker_{a}_{b}.log'
        with log_path.open('w') as log:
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
    step = 2 if preview else 1
    fps = 15 if preview else 30
    # Flash-forward hook: play last 2.0s (60 frames) FIRST, then chronological build!
    order = [*range(1381, 1441, step), *range(1, 1381, step)]
    with tempfile.TemporaryDirectory(dir=out_dir) as tmp:
        seq = Path(tmp)
        for i, f in enumerate(order):
            src = frames_dir / f'frame_{f:04d}.png'
            if not src.is_file():
                src = frames_dir / f'frame_{max(1, f - 1):04d}.png'
            (seq / f'{i:04d}.png').symlink_to(src.resolve())
        vf = (
            'scale=1080:1920:flags=lanczos,eq=saturation=1.10:contrast=1.04,ass=captions.ass'
            if preview else
            'crop=972:1728:54:0,scale=1080:1920:flags=lanczos,eq=saturation=1.10:contrast=1.04,ass=captions.ass'
        )
        subprocess.run([
            'ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(fps), '-i', str(seq / '%04d.png'),
            '-i', str(out_dir / 'master.wav'), '-vf', vf,
            '-c:v', 'libx264', '-threads', '6', '-preset', 'veryfast' if preview else 'fast',
            '-crf', '21' if preview else '16', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(final_mp4),
        ], check=True, cwd=out_dir)
    build_contact_sheet(final_mp4, out_dir / 'contact_l3.jpg', count=16)
    print('ENCODED:', final_mp4)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'preview'
    preview = mode == 'preview'
    out_dir = ROOT / 'tmp' / ('bunker_l3_preview' if preview else 'bunker_l3_final')
    frames_dir = out_dir / 'frames'
    final_mp4 = ROOT / 'promo-video' / 'export' / ('hidden-bunker-l3-preview.mp4' if preview else 'hidden-bunker-l3-48s.mp4')
    out_dir.mkdir(parents=True, exist_ok=True)
    build_audio(out_dir)
    render_frames(frames_dir, preview=preview)
    encode_video(out_dir, frames_dir, final_mp4, preview=preview)


if __name__ == '__main__':
    main()
