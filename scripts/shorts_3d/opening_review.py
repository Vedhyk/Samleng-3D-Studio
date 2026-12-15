"""Render silent Blender opening variants to isolated caches and compare their motion."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
from audience_plan import validate_audience
from scene_dependencies import scene_sources
from shot_render import render, HERE, ROOT


def variants(config):
    if not re.fullmatch('[a-z0-9-]+', config['name']):
        raise ValueError('Invalid study name')
    if len(config['options']) != 3 or len({o['choice'] for o in config['options']}) != 3:
        raise ValueError('Select three different openings')
    if not 60 <= config['frames'] <= 90:
        raise ValueError('Compare two to three seconds at 30 fps')
    brief = json.loads((HERE/config['audience']).read_text())
    validate_audience(brief)
    data = json.loads((HERE/config['plan']).read_text())
    if data['fps'] != 30:
        raise ValueError('Expected 30 fps')
    for tag, option in zip('ABC',config['options']):
        idx = option['choice']
        if type(idx) is not int or not 0 <= idx < len(brief['hooks']):
            raise ValueError('Invalid hook choice')
        plan = dict(frames=config['frames'], fps=30, holds=[],
                    events={**data['events'],**option}, production={'render_contract':'events-v1'})
        yield tag, brief['hooks'][idx], plan


def motion(folder, count):
    deltas = []
    before = None
    for i in range(1, count+1):
        with Image.open(folder/f'frame_{i:04d}.jpg') as im:
            now = im.convert('L').resize((108,192)).crop((5,19,103,172))
        if before is not None:
            diff = ImageChops.difference(now,before)
            deltas.append(ImageStat.Stat(diff).mean[0])
        before = now
    return dict(movingFrames=sum(v>.2 for v in deltas), meanDelta=round(sum(deltas)/len(deltas),3))


def encode(src, dest, count):
    subprocess.run(['ffmpeg','-v','error','-y','-framerate','30','-start_number','1',
                    '-i', str(src/'frame_%04d.jpg'),'-frames:v',str(count),'-an',
                    '-c:v','libx264','-pix_fmt','yuv420p','-crf','15','-movflags','+faststart',
                    str(dest)], check=True)


def study(path, draft=False, full=False):
    cfg = json.loads(path.read_text())
    n = cfg['frames']
    samples = [1,n//4,n//2,3*n//4,n]
    builder = HERE/cfg['builder']
    deps = scene_sources(HERE,[builder])
    original = json.loads((HERE/cfg['plan']).read_text())['production']
    deps += [ROOT/a for a in original.get('assets', [])]
    base = ROOT/'tmp'/'openings'/cfg['name']/('full' if full else 'preview')
    base.mkdir(parents=True,exist_ok=True)
    sheet = Image.new('RGB',(5*180,3*320))
    results = {}
    for row,(tag,hook,plan) in enumerate(variants(cfg)):
        target = base/tag
        target.mkdir(exist_ok=True)
        file = target/'plan.json'
        file.write_text(json.dumps(plan))
        src = render(file,builder,target,not full,deps,selected=samples if draft else None)
        for i,frame in enumerate(samples):
            with Image.open(src/f'frame_{frame:04d}.jpg') as im:
                sheet.paste(im.resize((180,320)),(i*180,row*320))
        if not draft:
            results[tag] = dict(hook, **motion(src,n))
            encode(src,base/f'{tag}.mp4',n)
        print(tag,hook['line'],flush=True)
    sheet.save(base/('draft.jpg' if draft else 'review.jpg'),quality=94)
    if not draft:
        (base/'review.json').write_text(json.dumps(results,indent=2,ensure_ascii=False))
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(base/'A.mp4'),'-i',str(base/'B.mp4'),
                        '-i',str(base/'C.mp4'),'-filter_complex','hstack=inputs=3',
                        '-c:v','libx264','-crf','16','-movflags','+faststart',
                        str(base/'compare.mp4')],check=True)
    print(base)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config',type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--draft', action='store_true')
    mode.add_argument('--full', action='store_true')
    args = parser.parse_args()
    study(args.config,args.draft,args.full)
