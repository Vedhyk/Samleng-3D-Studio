"""Universal Topic-Agnostic V3 3D Shorts Engine (Gates 1-5):
Gate 1 audit -> Gate 2 Audio-First timings.json -> Gate 3-5 2x-faster M5 Metal render -> QA audit."""
import concurrent.futures
import hashlib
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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_sound as bs
from audit_script import audit_beats
from contact_sheet import build_contact_sheet

BLENDER = shutil.which('blender') or '/opt/homebrew/bin/blender'
FPS = 30


def synth_sfx(name, rng):
    if name == 'boom':
        count = int(0.85 * bs.RATE)
        t = np.arange(count) / bs.RATE
        freq = 92.0 * np.exp(-t * 4.5) + 28.0
        sub = np.sin(2 * np.pi * np.cumsum(freq) / bs.RATE) * np.exp(-t * 4.2)
        crunch = np.convolve(rng.normal(size=count), np.ones(14) / 14, 'same') * np.exp(-t * 7.0)
        return (0.85 * sub + 0.45 * crunch) * np.clip(t * 200, 0, 1), -25
    if name == 'zap':
        count = int(0.45 * bs.RATE)
        t = np.arange(count) / bs.RATE
        buzz = np.sign(np.sin(2 * np.pi * 120.0 * t)) * 0.4
        crackle = np.convolve(rng.normal(size=count), np.ones(6) / 6, 'same') * (rng.random(count) > 0.7)
        return (buzz + 1.4 * crackle) * np.exp(-t * 6.5) * np.clip(t * 400, 0, 1), -26
    if name == 'beep':
        count = int(0.95 * bs.RATE)
        t = np.arange(count) / bs.RATE
        out = np.zeros(count)
        for s in (0.0, 0.30, 0.60):
            m = (t >= s) & (t < s + 0.14)
            u = t[m] - s
            out[m] = np.sin(2 * np.pi * 1680.0 * u) * np.clip(u * 250, 0, 1) * np.clip((0.14 - u) * 250, 0, 1)
        return out, -30
    if name == 'levelup':
        count = int(0.55 * bs.RATE)
        t = np.arange(count) / bs.RATE
        out = np.zeros(count)
        for i, freq in enumerate((523.25, 659.25, 783.99, 1046.5)):
            s = i * 0.065
            m = t >= s
            u = t[m] - s
            out[m] += (0.45 * np.sin(2 * np.pi * freq * u) + 0.18 * np.sin(2 * np.pi * freq * 2 * u)) * np.exp(-u * 9.5)
        return out * np.clip(t * 300, 0, 1), -28
    if name == 'pop':
        count = int(0.11 * bs.RATE)
        t = np.arange(count) / bs.RATE
        freq = 280.0 + 620.0 * np.exp(-t * 28.0)
        return np.sin(2 * np.pi * np.cumsum(freq) / bs.RATE) * np.exp(-t * 32.0) * np.clip(t * 400, 0, 1), -27
    lvl = -31 if name in ('water', 'drain', 'gravel') else -29
    return bs.foley(name, rng), lvl


def append_comic_popups(ass_path, popups):
    if not popups:
        return
    txt = ass_path.read_text()
    style = 'Style: Popup,Arial Black,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H60000000,-1,0,0,0,100,100,2,0,1,8,3,5,40,40,40,1\n'
    txt = txt.replace('[Events]\n', style + '[Events]\n')
    extra = []
    for a, b, label, col, tilt in popups:
        tag = f'{{\\pos(540,660)\\frz{tilt}\\c{col}\\fscx30\\fscy30\\t(0,110,\\fscx108\\fscy108)\\t(110,180,\\fscx100\\fscy100)}}'
        extra.append(f'Dialogue: 1,{bs.timestamp(round(a*FPS))},{bs.timestamp(round(b*FPS))},Popup,,0,0,0,,{tag}{label}')
    ass_path.write_text(txt + '\n'.join(extra) + '\n')


from product_settings import configure_fast_eevee


def run_v3_episode(slug, scene_script, beats, popups, foley_cues, preview=False, workers=2):
    """Execute Gates 1-5 linearly for any topic with zero duplicated runner boilerplate."""
    total_frames = round(beats[-1][1] * FPS)
    duration = total_frames / FPS
    out_dir = ROOT / 'tmp' / f'{slug}_{"preview" if preview else "final"}'
    frames_dir = out_dir / 'frames'
    final_mp4 = ROOT / 'promo-video' / 'export' / f'{slug}-{"preview" if preview else f"{duration:g}s"}.mp4'
    out_dir.mkdir(parents=True, exist_ok=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    # Gate 1: Viral Script Audit
    audit = audit_beats(f'{slug} ({duration}s)', beats)
    if not audit['ok']:
        raise RuntimeError('Gate 1 script audit failed: ' + '; '.join(audit['issues']))

    # Gate 2: Audio-First synthesis -> locked timings.json
    beat_dicts = [{'start': a, 'end': b, 'stage': st, 'cards': txt.split('|')} for a, b, st, txt in beats]
    use_neural = bs.prefetch_neural(beat_dicts)
    if not use_neural and not preview:
        raise RuntimeError("Final render requires neural speech with word boundaries")
    vo = np.zeros(round(duration * bs.RATE))
    events, slices, beat_frames, word_onsets = [], [], {}, []
    for i, line in enumerate(beat_dicts):
        audio, _, words, _ = bs.say(line, out_dir, i, use_neural)
        s_idx = round(line['start'] * bs.RATE)
        e_idx = min(len(vo), s_idx + len(audio))
        vo[s_idx:e_idx] = audio[:e_idx - s_idx]
        ev, sl = bs.caption_events(line, audio, words)
        events.extend(ev)
        slices.extend(sl)
        beat_frames[line['stage']] = [max(1, round(line['start'] * FPS) + 1), round(line['end'] * FPS)]
        for w in (words or []):
            t_w = round(line['start'] + float(w.get('start', 0.0)), 3)
            word_onsets.append({'word': str(w.get('text', '')).strip(), 't': t_w, 'frame': max(1, round(t_w * FPS) + 1)})
    bs.captions(out_dir, events, slices)
    append_comic_popups(out_dir / 'captions.ass', popups)

    bed = bs.level(np.resize(bs.decode(bs.BANK / 'bgm-upbeat-nocopyright.mp3'), len(vo)), -33)
    bed[:4800] *= np.linspace(0, 1, 4800)
    bed[-20000:] *= np.linspace(1, 0, 20000)
    rng, fx = np.random.default_rng(int(hashlib.sha256(slug.encode()).hexdigest()[:8],16)), np.zeros_like(vo)
    merged_cues = list(foley_cues)
    # Avoid consuming stale events from earlier renders. Resolve this run only.
    events_path = out_dir / 'events.json'
    events_path.write_text(json.dumps([dict(t=t,kind=name) for t,name in merged_cues]))
    for t, name in merged_cues:
        a = max(0, int(t * bs.RATE))
        raw, lvl = synth_sfx(name, rng)
        sample = bs.level(raw, lvl)
        fx[a:a + len(sample)] += sample[:len(fx) - a]
    mix = vo + bed + fx
    bs.save(out_dir / 'mix.wav', mix / max(1, abs(mix).max() * 1.02))
    # Closed-loop loudness master solver (hits -13.2 +-0.4 LUFS, <= -1.0 dBTP automatically!)
    def _measure_lufs(wav_path):
        r = subprocess.run(
            ['ffmpeg', '-nostats', '-i', str(wav_path), '-af', 'loudnorm=I=-13:TP=-1:LRA=4:print_format=json', '-f', 'null', '-'],
            check=True, stderr=subprocess.PIPE, text=True,
        )
        return float(json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}') + 1])['input_i'])

    gain = 2.35
    for _ in range(7):
        subprocess.run([
            'ffmpeg', '-loglevel', 'error', '-y', '-i', str(out_dir / 'mix.wav'),
            '-af', f'aresample=192000,acompressor=threshold=0.115:ratio=3:attack=3:release=80:makeup=2,volume={gain:.4f},alimiter=limit=0.79:level=false:latency=1,aresample=48000',
            '-ar', '48000', str(out_dir / 'master.wav'),
        ], check=True)
        cur_lufs = _measure_lufs(out_dir / 'master.wav')
        if abs(cur_lufs + 13.2) <= .3:
            break
        gain = max(0.5, min(6.0, gain * (10 ** ((-13.2 - cur_lufs) / 20.0))))
    timings_path = out_dir / 'timings.json'
    timings_path.write_text(json.dumps({
        'fps': FPS, 'total_frames': total_frames, 'beats': beat_frames, 'wordOnsets': word_onsets,
    }, indent=2))

    # Gate 3-4: 2-worker fast Metal render (with SHA-256 scene+timings cache skip when only audio/captions changed)
    from shot_render import fingerprint, valid
    files=[Path(scene_script),timings_path,Path(__file__)]
    files.extend(HERE / (name+'.py') for name in ('build_world','char_presets','lookdev','biomes',
                         'pool_materials','pool_full_50s','product_settings','scene_qa'))
    files.extend((ROOT/'tmp/char_presets').glob('*.glb'))
    files.extend((ROOT/'tmp/pbr_assets').glob('*.jpg'))
    sig=fingerprint(files,dict(preview=preview,build=subprocess.check_output(
                    [BLENDER,'--version'],text=True).splitlines()[:5]))
    frames_dir=frames_dir/sig
    frames_dir.mkdir(exist_ok=True)
    sig_file=frames_dir/'.render_sig'
    step, fps = (2, 15) if preview else (1, FPS)
    def complete():
        return all(valid(frames_dir/f'frame_{f:04d}.jpg',(540,960) if preview else (1080,1920))
                   for f in range(1,total_frames+1,step))
    cached_ok=sig_file.is_file() and sig_file.read_text()==sig and complete()
    if not cached_ok:
        chunk = total_frames // workers
        ranges = [(i * chunk + 1, total_frames if i == workers - 1 else (i + 1) * chunk) for i in range(workers)]
        extra = ['--preview'] if preview else []
        def worker(a, b):
            with (frames_dir / f'worker_{a}_{b}.log').open('w') as log:
                subprocess.run(
                    [BLENDER, '-b', '-t', '4', '--python-exit-code', '1', '-P', str(scene_script), '--',
                     str(timings_path), str(frames_dir), str(a), str(b), *extra],
                    check=True, stdout=log, stderr=subprocess.STDOUT,
                )
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            for fut in [pool.submit(worker, a, b) for a, b in ranges]:
                fut.result()
        if not complete():
            raise RuntimeError("Missing or corrupt EEVEE frames")
        sig_file.write_text(sig)

    # Gate 5: Encode + Timestamped Contact Sheet + Loudness Audit
    step, fps = (2, 15) if preview else (1, FPS)
    ext = 'jpg' if any(frames_dir.glob('frame_*.jpg')) else 'png'
    with tempfile.TemporaryDirectory(dir=out_dir) as tmp:
        seq = Path(tmp)
        for i, f in enumerate(range(1, total_frames + 1, step)):
            src = frames_dir / f'frame_{f:04d}.{ext}'
            if not src.is_file():
                raise FileNotFoundError(src)
            (seq / f'{i:04d}.{ext}').symlink_to(src.resolve())
        subprocess.run([
            'ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(fps), '-i', str(seq / f'%04d.{ext}'),
            '-i', str(out_dir / 'master.wav'),
            '-vf', 'scale=1080:1920:flags=lanczos,eq=saturation=1.10:contrast=1.04,vignette=PI/9,ass=captions.ass',
            '-c:v', 'libx264', '-threads', '6', '-preset', 'veryfast' if preview else 'fast',
            '-crf', '21' if preview else '16', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(final_mp4),
        ], check=True, cwd=out_dir)
    build_contact_sheet(final_mp4, out_dir / 'contact_qa.jpg', timings_json=timings_path)
    # Auto-deliver Publishing Kit: high-contrast Thumbnail + SRT + ready-to-post YouTube/TikTok copy!
    pub_dir = final_mp4.parent / f'{slug}-preview-kit' if preview else final_mp4.parent / f'{slug}-kit'
    pub_dir.mkdir(parents=True, exist_ok=True)
    thumb_t = max(1.0, duration - 2.5)
    subprocess.run([
        'ffmpeg', '-y', '-v', 'error', '-ss', f'{thumb_t:.2f}', '-i', str(final_mp4),
        '-frames:v', '1', '-vf', 'eq=saturation=1.16:contrast=1.08', '-q:v', '2', str(pub_dir / 'thumbnail.jpg'),
    ], check=True)
    shutil.copyfile(out_dir / 'captions.srt', pub_dir / 'captions.srt')
    hook_line = beats[0][3].replace('|', ' ')
    post_md = (
        f'# {slug.replace("-", " ").title()}\n\n'
        f'## Hook / Description\n{hook_line}\n\n'
        f'## Tags\n#3danimation #engineering #howitworks #shorts #blender3d\n'
    )
    (pub_dir / 'post_copy.md').write_text(post_md)
    ln = subprocess.run(
        ['ffmpeg', '-nostats', '-i', str(final_mp4), '-vn', '-af', 'loudnorm=I=-13:TP=-1:LRA=4:print_format=json', '-f', 'null', '-'],
        check=True, stderr=subprocess.PIPE, text=True,
    )
    meter = json.loads(ln.stderr[ln.stderr.rindex('{'):ln.stderr.rindex('}') + 1])
    if abs(float(meter['input_i'])+13.2)>.4 or float(meter['input_tp'])>-1:
        raise RuntimeError(f'Encoded audio outside delivery limits: {meter}')
    summary = {
        'file': str(final_mp4), 'publishingKit': str(pub_dir), 'durationSec': duration,
        'lufs': float(meter['input_i']), 'truePeakDbtp': float(meter['input_tp']),
    }
    (out_dir / 'audit.json').write_text(json.dumps(summary, indent=2))
    print('V3 ENGINE DONE:', json.dumps(summary))
    return summary
