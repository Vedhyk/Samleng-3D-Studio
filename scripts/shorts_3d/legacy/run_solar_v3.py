"""48-second Home Solar V3 orchestrator: Gate 1 viral audit -> Gate 2 Audio-First locked timings.json
-> Gate 3 audio-driven Blender 3D house cutaway -> Gate 4 2-min rough-cut preview / final 1080p."""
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
from audit_script import audit_beats
from contact_sheet import build_contact_sheet

DURATION = 48
FPS = 30
BLENDER = shutil.which('blender') or '/opt/homebrew/bin/blender'
SCENE = HERE / 'build_solar_v3.py'

# 3-Act V3 Script: ZERO em-dashes, dry humor, concrete numbers, Real-World Twist!
BEATS = [
    (0.0,  3.6,  'Hook',      'What happens if you slap|solar panels on your roof?|Let us test it.'),
    (3.6,  7.4,  'FlatRoof',  'Lay panels flat in the shade,|but they lose half their power.'),
    (7.4,  11.0, 'Tilt',      'The fix? Bolt aluminum rails|and tilt them toward the sun.'),
    (11.0, 15.2, 'DCFry',     'Plug straight into your outlets.|Congrats, you just fried your TV.'),
    (15.2, 19.2, 'Inverter',  'Panels make DC power.|An inverter flips it to|120 volt AC.'),
    (19.2, 23.0, 'Night',     'Works great, until sunset.|Your whole house goes pitch black.'),
    (23.0, 27.2, 'Battery',   'So mount a home battery wall.|It stores daytime power|for the night.'),
    (27.2, 31.4, 'Grid',      'Only catch? At noon,|your battery fills up fast.'),
    (31.4, 35.6, 'Export',    'A smart meter sends extra power|back to the grid,|spinning your bill backward.'),
    (35.6, 40.0, 'Twist1',    'And this lasts over 25 years.|Modern silicon panels turn|20 percent of sunlight'),
    (40.0, 44.0, 'Twist2',    'into clean electricity|with zero moving parts.'),
    (44.0, 48.0, 'Payoff',    'Congrats, your roof is now|a tiny power plant.'),
]

COMIC_POPUPS = [
    (4.6,  7.1,  'HALF POWER!', '&H003838FF&', -6),
    (8.6,  10.8, 'TILTED!',     '&H0055FF66&',  5),
    (12.4, 15.0, 'FRIED!',      '&H003838FF&', -7),
    (16.6, 19.0, 'DC TO AC!',   '&H0055FF66&',  5),
    (20.4, 22.8, 'BLACKOUT!',   '&H003838FF&', -6),
    (24.4, 27.0, 'BATTERY ON!', '&H0055FF66&',  6),
    (32.6, 35.4, 'SELL POWER!', '&H0000EAFF&', -5),
    (37.2, 40.0, '25+ YEARS!',  '&H0055FF66&',  5),
]

FOLEY_CUES = [
    (0.05, 'levelup'), (7.50, 'metal'), (10.40, 'levelup'), (12.40, 'zap'),
    (15.40, 'click'), (18.40, 'levelup'), (19.60, 'whoosh-short'), (23.20, 'click'),
    (26.40, 'levelup'), (31.60, 'pop'), (34.80, 'levelup'), (44.00, 'levelup'),
]


def synth_zap(rng):
    count = int(0.45 * bs.RATE)
    t = np.arange(count) / bs.RATE
    buzz = np.sign(np.sin(2 * np.pi * 120.0 * t)) * 0.4
    crackle = np.convolve(rng.normal(size=count), np.ones(6) / 6, 'same') * (rng.random(count) > 0.7)
    return (buzz + 1.4 * crackle) * np.exp(-t * 6.5) * np.clip(t * 400, 0, 1)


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
    style = 'Style: Popup,Arial Black,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H60000000,-1,0,0,0,100,100,2,0,1,8,3,5,40,40,40,1\n'
    txt = txt.replace('[Events]\n', style + '[Events]\n')
    extra = []
    for a, b, label, col, tilt in COMIC_POPUPS:
        tag = f'{{\\pos(540,660)\\frz{tilt}\\c{col}\\fscx30\\fscy30\\t(0,110,\\fscx108\\fscy108)\\t(110,180,\\fscx100\\fscy100)}}'
        extra.append(f'Dialogue: 1,{bs.timestamp(round(a*30))},{bs.timestamp(round(b*30))},Popup,,0,0,0,,{tag}{label}')
    ass_path.write_text(txt + '\n'.join(extra) + '\n')


def build_audio_and_timings(out_dir):
    # Gate 1: Automated Viral Script Audit BEFORE any audio or Blender work!
    audit = audit_beats('solar_v3 (48s)', BEATS)
    print('GATE 1 AUDIT:', json.dumps(audit))
    if not audit['ok']:
        raise RuntimeError('Script failed Gate 1 audit: ' + '; '.join(audit['issues']))

    beats = [{'start': a, 'end': b, 'stage': st, 'cards': txt.split('|')} for a, b, st, txt in BEATS]
    use_neural = bs.prefetch_neural(beats)
    vo = np.zeros(DURATION * bs.RATE)
    events, slices, stats, voices = [], [], [], set()
    beat_frames = {}
    for i, line in enumerate(beats):
        audio, tempo, words, used = bs.say(line, out_dir, i, use_neural)
        voices.add(used)
        start = round(line['start'] * bs.RATE)
        end_idx = min(len(vo), start + len(audio))
        vo[start:end_idx] = audio[:end_idx - start]
        ev, sl = bs.caption_events(line, audio, words)
        events.extend(ev)
        slices.extend(sl)
        beat_frames[line['stage']] = [max(1, round(line['start'] * FPS) + 1), round(line['end'] * FPS)]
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
    rng = np.random.default_rng(202)
    fx = np.zeros_like(vo)
    for t, name in FOLEY_CUES:
        a = int(t * bs.RATE)
        if name == 'zap': raw, lvl = synth_zap(rng), -26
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
    # Gate 2: Write locked timings.json directly consumed by Blender!
    timings = {'fps': FPS, 'total_frames': DURATION * FPS, 'beats': beat_frames}
    (out_dir / 'timings.json').write_text(json.dumps(timings, indent=2))
    print('GATE 2 AUDIO OK:', '+'.join(sorted(voices)), 'cards:', len(events), 'slices:', len(slices))
    for r in stats:
        print(f"  {r['stage']:10s} slot={r['slot']:.2f}s spoken={r['spoken']:.2f}s breath={r['breath']:.2f}s tempo={r['tempo']:.3f}")


def render_frames(out_dir, frames_dir, preview=False):
    frames_dir.mkdir(parents=True, exist_ok=True)
    ranges = [(1, 360), (361, 720), (721, 1080), (1081, 1440)]
    extra = ['--preview'] if preview else []
    def worker(a, b):
        with (frames_dir / f'worker_{a}_{b}.log').open('w') as log:
            subprocess.run(
                [BLENDER, '-b', '-t', '3', '--python-exit-code', '1', '-P', str(SCENE), '--',
                 str(out_dir / 'timings.json'), str(frames_dir), str(a), str(b), *extra],
                check=True, stdout=log, stderr=subprocess.STDOUT,
            )
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for fut in [pool.submit(worker, a, b) for a, b in ranges]:
            fut.result()
    print('RENDER OK:', len(list(frames_dir.glob('frame_*.png'))), 'frames')


def encode_video(out_dir, frames_dir, final_mp4, preview=False):
    final_mp4.parent.mkdir(parents=True, exist_ok=True)
    step, fps = (2, 15) if preview else (1, 30)
    # Straight chronological order (1..1440) because Blender reads locked beat frames directly! ZERO sync drift!
    order = list(range(1, DURATION * FPS + 1, step))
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
    build_contact_sheet(final_mp4, out_dir / 'contact_solar.jpg', timings_json=out_dir / 'timings.json')
    probe = json.loads(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(final_mp4)], text=True
    ))
    vid = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    aud = next(s for s in probe['streams'] if s['codec_type'] == 'audio')
    ln = subprocess.run(
        ['ffmpeg', '-nostats', '-i', str(final_mp4), '-vn', '-af', 'loudnorm=I=-13:TP=-1:LRA=4:print_format=json', '-f', 'null', '-'],
        check=True, stderr=subprocess.PIPE, text=True,
    )
    meter = json.loads(ln.stderr[ln.stderr.rindex('{'):ln.stderr.rindex('}') + 1])
    audit = {'file': str(final_mp4), 'width': vid['width'], 'height': vid['height'], 'fps': vid['r_frame_rate'],
             'frames': int(vid['nb_frames']), 'durationSec': round(float(aud['duration']), 2),
             'lufs': float(meter['input_i']), 'truePeakDbtp': float(meter['input_tp'])}
    (out_dir / 'audit.json').write_text(json.dumps(audit, indent=2))
    print('ENCODED & AUDITED:', json.dumps(audit))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'preview'
    preview = mode == 'preview'
    out_dir = ROOT / 'tmp' / ('solar_v3_preview' if preview else 'solar_v3_final')
    frames_dir = out_dir / 'frames'
    final_mp4 = ROOT / 'promo-video' / 'export' / ('home-solar-v3-preview.mp4' if preview else 'home-solar-v3-48s.mp4')
    out_dir.mkdir(parents=True, exist_ok=True)
    build_audio_and_timings(out_dir)
    render_frames(out_dir, frames_dir, preview=preview)
    encode_video(out_dir, frames_dir, final_mp4, preview=preview)


if __name__ == '__main__':
    main()
