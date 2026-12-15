"""End-to-end 55-second Hidden Underground Bunker 3D Short orchestrator."""
import concurrent.futures
import json
import shutil
import subprocess
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_sound as bs

DURATION = 55
FRAMES = DURATION * 30
BLENDER = shutil.which('blender') or '/opt/homebrew/bin/blender'
SCENE = HERE / 'build_bunker.py'

BEATS = [
    (0.0,  4.0,  'Flood',      'Bury a concrete box|in your yard—|and it floods.'),
    (4.0,  7.5,  'Seepage',    'Groundwater pushes|straight through|bare concrete.'),
    (7.5,  11.5, 'Membrane',   'Lay gravel first,|then wrap the pit|in waterproof membrane.'),
    (11.5, 15.0, 'SoilLoad',   'Works great—|until you pile dirt|back on top.'),
    (15.0, 19.5, 'Crack',      'Problem is,|tons of heavy soil|snap a flat roof.'),
    (19.5, 24.0, 'SteelVault', 'The fix?|Pour thick walls,|then lock in|steel I-beams.'),
    (24.0, 27.0, 'Rebar',      'Cross them with rebar|and cast the vault.'),
    (27.0, 31.5, 'CO2Fog',     'Seal the hatch.|Only catch?|Stale air builds up|in hours.'),
    (31.5, 36.0, 'Snorkels',   'Run hidden orange|and blue vents|to a HEPA filter.'),
    (36.0, 40.5, 'Interior',   'Line the floor|in warm cedar,|add bunks and crates.'),
    (40.5, 44.5, 'Glass',      'Slide in|thick cutaway glass|to inspect the vault.'),
    (44.5, 49.0, 'Camo',       'Cover the roof|with live grass—|hidden from above.'),
    (49.0, 55.0, 'Reveal',     'Congrats—|a hidden bunker.|Skip one layer,|and it fails.'),
]

FOLEY_CUES = [
    (0.2, 'water'), (4.2, 'drain'), (7.7, 'gravel'), (10.1, 'whoosh-short'),
    (14.2, 'thump'), (16.2, 'thump'), (19.8, 'thump'), (22.2, 'metal'),
    (23.8, 'metal'), (25.1, 'thump'), (26.6, 'click'), (30.5, 'whoosh-short'),
    (32.0, 'click'), (35.6, 'wood'), (37.2, 'wood'), (41.0, 'click-soft'),
    (43.2, 'gravel'), (48.5, 'click-soft'),
]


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
    bed = bs.decode(bs.BANK / 'bgm-upbeat-nocopyright.mp3')
    bed = bs.level(np.resize(bed, len(vo)), -33)
    bed[:4800] *= np.linspace(0, 1, 4800)
    bed[-24000:] *= np.linspace(1, 0, 24000)
    rng = np.random.default_rng(91)
    fx = np.zeros_like(vo)
    for t, name in FOLEY_CUES:
        a = int(t * bs.RATE)
        sample = bs.level(bs.foley(name, rng), -31 if name in ('water', 'drain', 'gravel') else -29)
        fx[a:a + len(sample)] += sample[:len(fx) - a]
    mix = vo + bed + fx
    bs.save(out_dir / 'mix.wav', mix / max(1, abs(mix).max() * 1.02))
    subprocess.run([
        'ffmpeg', '-loglevel', 'error', '-y', '-i', str(out_dir / 'mix.wav'),
        '-af', 'aresample=192000,acompressor=threshold=0.115:ratio=3:attack=3:release=80:makeup=2,volume=2.45,alimiter=limit=0.77:level=false:latency=1,aresample=48000',
        '-ar', '48000', str(out_dir / 'master.wav'),
    ], check=True)
    report = {'voice': '+'.join(sorted(voices)), 'cards': len(events), 'wordSlices': len(slices), 'beats': stats}
    (out_dir / 'sound.json').write_text(json.dumps(report, indent=2))
    print('AUDIO OK:', report['voice'], 'cards:', report['cards'], 'slices:', report['wordSlices'])
    for row in stats:
        print(f"  {row['stage']:11s} slot={row['slot']:.2f}s spoken={row['spoken']:.2f}s breath={row['breath']:.2f}s tempo={row['tempo']:.3f}")


def render_frames(frames_dir):
    frames_dir.mkdir(parents=True, exist_ok=True)
    ranges = [(1, 412), (413, 825), (826, 1237), (1238, 1650)]
    def worker(a, b):
        log_path = frames_dir / f'worker_{a}_{b}.log'
        with log_path.open('w') as log:
            subprocess.run(
                [BLENDER, '-b', '-t', '3', '--python-exit-code', '1', '-P', str(SCENE), '--', str(frames_dir), str(a), str(b)],
                check=True, stdout=log, stderr=subprocess.STDOUT,
            )
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(worker, a, b) for a, b in ranges]
        for fut in futs:
            fut.result()
    count = len(list(frames_dir.glob('frame_*.png')))
    if count != FRAMES:
        raise RuntimeError(f'Expected {FRAMES} frames, got {count}')
    print(f'RENDER OK: {count} frames')


def encode_and_audit(out_dir, frames_dir, final_mp4):
    final_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        'ffmpeg', '-loglevel', 'error', '-y',
        '-framerate', '30', '-i', str(frames_dir / 'frame_%04d.png'),
        '-i', str(out_dir / 'master.wav'),
        '-vf', 'crop=972:1728:54:0,scale=1080:1920:flags=lanczos,eq=saturation=1.10:contrast=1.04,ass=captions.ass',
        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
        '-c:v', 'libx264', '-threads', '6', '-preset', 'fast', '-crf', '16', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(final_mp4),
    ], check=True, cwd=out_dir)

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
    subprocess.run([
        'ffmpeg', '-y', '-v', 'error', '-i', str(final_mp4),
        '-vf', 'fps=16/55,scale=270:480,tile=4x4', '-frames:v', '1', str(out_dir / 'contact_final.jpg'),
    ], check=True)
    summary = {
        'file': str(final_mp4),
        'width': vid['width'], 'height': vid['height'], 'fps': vid['r_frame_rate'],
        'frames': int(vid['nb_frames']), 'durationSec': round(float(aud['duration']), 2),
        'lufs': float(meter['input_i']), 'truePeakDbtp': float(meter['input_tp']),
    }
    (out_dir / 'audit.json').write_text(json.dumps(summary, indent=2))
    print('AUDIT:', json.dumps(summary))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'all'
    out_dir = ROOT / 'tmp' / 'bunker_55s'
    frames_dir = out_dir / 'frames'
    final_mp4 = ROOT / 'promo-video' / 'export' / 'hidden-bunker-55s.mp4'
    out_dir.mkdir(parents=True, exist_ok=True)
    if mode in ('audio', 'all'):
        build_audio(out_dir)
    if mode in ('render', 'all'):
        render_frames(frames_dir)
    if mode in ('encode', 'all'):
        encode_and_audit(out_dir, frames_dir, final_mp4)


if __name__ == '__main__':
    main()
