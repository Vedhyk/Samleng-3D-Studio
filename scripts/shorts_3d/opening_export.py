"""Package three locally reviewed portrait studies and a synchronized comparison."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path
from shot_render import ROOT


def verify(path, frames, size):
    stream = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(path)]))['streams']
    if len(stream) != 1 or stream[0]['codec_type'] != 'video':
        raise ValueError('Expected one silent video stream')
    track = stream[0]
    if ((track['width'],track['height']) != size or track['avg_frame_rate'] != '30/1'
            or int(track['nb_read_frames']) != frames):
        raise ValueError(f'Incomplete opening: {path}')


def package(base, destination, frames):
    if destination.exists():
        raise FileExistsError('Use a new study ID for each reviewed version')
    rows = json.loads((base/'review.json').read_text())
    if set(rows) != set('ABC'):
        raise ValueError('Expected all three candidates')
    args = ['ffmpeg','-v','error','-y']
    filters = []
    for i, tag in enumerate('ABC'):
        src = base/f'{tag}.mp4'
        verify(src, frames, (1080,1920))
        if rows[tag]['movingFrames'] < 6:
            raise ValueError(f'Inspect static opening {tag}')
        args.extend(['-i',src])
        text = base/f'line-{tag}.txt'
        text.write_text(rows[tag]['line'])
        style = 'fontfile=/System/Library/Fonts/Supplemental/Arial Bold.ttf'
        filters.append(
            f'[{i}:v]scale=540:960,pad=560:1080:10:58:color=0x0B1524,'
            f'drawtext={style}:fontsize=24:fontcolor=0xF9C979:x=(w-tw)/2:y=18:text={tag},'
            f'drawtext={style}:textfile={text.name}:expansion=none:fontsize=24:'
            f'fontcolor=white:x=(w-tw)/2:y=1034[v{i}]')
    filters.append('[v0][v1][v2]hstack=inputs=3[out]')
    comparison = base/'openings.mp4'
    subprocess.run(args+['-filter_complex',';'.join(filters),'-map','[out]','-an',
                         '-c:v','libx264','-pix_fmt','yuv420p','-crf','15',
                         '-movflags','+faststart',comparison],cwd=base,check=True)
    verify(comparison, frames, (1680,1080))
    destination.mkdir(parents=True)
    for file in ['A.mp4','B.mp4','C.mp4','openings.mp4','review.json','review.jpg']:
        shutil.copy2(base/file,destination/file)
    print(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config', type=Path)
    parser.add_argument('version',type=int)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    from opening_review import variants
    list(variants(config))
    name = config['name']
    package(ROOT/'tmp/openings'/name/'full',
            ROOT/'promo-video/export'/f'{name}-openings-v{args.version}',config['frames'])
