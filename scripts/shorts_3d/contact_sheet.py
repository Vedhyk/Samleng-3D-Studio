"""Timestamped, beat-targeted FFmpeg Contact Sheet QA utility (Editroom pattern in pure FFmpeg).
Usage:
  python scripts/shorts_3d/contact_sheet.py <video.mp4> <out.jpg> [--timings timings.json] [--times 1.5,5.2,...]
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path


def probe_duration(video_path):
    out = subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(video_path)],
        text=True,
    )
    return max(0.1, float(out.strip()))


def build_contact_sheet(video_path, out_jpg, times=None, timings_json=None, count=16, tile_w=270, frames=None, fps=30):
    """Generate a dark-padded JPEG contact sheet with `%.1fs` timestamp badges on every tile."""
    video_path, out_jpg = Path(video_path), Path(out_jpg)
    dur = probe_duration(video_path)

    if frames:
        if any(f<1 or (f-1)/fps>=dur for f in frames):
            raise ValueError('Frame outside movie')
        wanted=[(f-1)/fps for f in frames]
    elif times:
        wanted = [min(max(0.0, float(t)), max(0.0, dur - 0.05)) for t in times][:16]
    elif timings_json and Path(timings_json).is_file():
        data = json.loads(Path(timings_json).read_text())
        fps = float(data.get('fps', 30))
        beats = data.get('beats', {})
        # Sample exact midpoint of every locked beat (up to 16)
        wanted = [min(dur - 0.05, ((a + b) * 0.5 - 1) / fps) for a, b in beats.values()][:16]
    else:
        n = max(1, min(16, int(count)))
        wanted = [(i + 0.5) * dur / n for i in range(n)]

    cols = min(4, len(wanted) if len(wanted) <= 4 else (3 if len(wanted) <= 6 else 4))
    rows = math.ceil(len(wanted) / cols)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for idx, t in enumerate(wanted):
            label = f'F{frames[idx]}  {t:.3f}s' if frames else f'{t:.1f}s'
            vf = (
                f"scale={tile_w}:-2,"
                f"drawtext=text='{label}':x=10:y=10:fontsize=22:fontcolor=white:"
                f"box=1:boxcolor=black@0.68:boxborderw=6"
            )
            subprocess.run(
                ['ffmpeg', '-y', '-v', 'error', '-ss', f'{max(0,t-.25/fps) if frames else t:.6f}', '-i', str(video_path),
                 '-frames:v', '1', '-vf', vf, str(tmp_dir / f't_{idx:02d}.png')],
                check=True,
            )
        out_jpg.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ['ffmpeg', '-y', '-v', 'error', '-i', str(tmp_dir / 't_%02d.png'),
             '-vf', f'tile={cols}x{rows}:padding=6:margin=6:color=0x1A1A1A',
             '-frames:v', '1', '-q:v', '3', str(out_jpg)],
            check=True,
        )
    return {'out': str(out_jpg), 'tiles': len(wanted), 'grid': f'{cols}x{rows}', 'times': [round(t, 2) for t in wanted]}


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        raise SystemExit('Usage: contact_sheet.py <video.mp4> <out.jpg> [--timings file] [--times t1,t2]')
    video, out = args[0], args[1]
    timings = args[args.index('--timings') + 1] if '--timings' in args else None
    times = [float(x) for x in args[args.index('--times') + 1].split(',')] if '--times' in args else None
    print(json.dumps(build_contact_sheet(video, out, times=times, timings_json=timings)))


if __name__ == '__main__':
    main()
