"""Compare dialogue-v1 mouth poses with visible motion in a decoded Summit movie.

This tests animated aperture, not linguistic accuracy. The colour threshold is
specific to these two faces under Summit lighting. Inspect other palettes first.
"""
from pathlib import Path
import json
import sys


def project_mouths(plan, output):
    import bpy
    from build_voices import setup, evaluate, reaction, NAMES
    from motion_probe import project

    data = json.loads(plan.read_text())
    events = data['events']
    scene,rig = setup(False,data['lip_sync'])
    scene.frame_end = data['frames']
    points = {}
    for frame in range(1,data['frames']+1):
        if not reaction(frame,events):
            continue
        evaluate(scene,rig,frame,events)
        bpy.context.view_layer.update()
        for name in NAMES:
            obj = scene.objects[name+' speech']
            if obj.hide_render:
                continue
            # Centre column, just above the tongue.
            vertex = obj.data.vertices[len(obj.data.vertices)//2-1]
            x,y = project(scene,obj.matrix_world@vertex.co)
            if frame in points:
                raise ValueError(f'Two speakers at frame {frame}')
            points[frame] = [name,round(x),round(y),data['lip_sync']['tracks'][name][frame-1][0]]
    output.write_text(json.dumps(points))


def measure(movie, frames, points):
    import subprocess
    import numpy as np

    rows = {}
    command = ['ffmpeg','-v','error','-i',str(movie),'-an','-vf','format=rgb24,extractplanes=g',
               '-f','rawvideo','-pix_fmt','gray','-']
    with subprocess.Popen(command,stdout=subprocess.PIPE) as proc:
        for f in range(1,frames+1):
            raw = proc.stdout.read(1080*1920)
            if len(raw)!=1080*1920:
                raise ValueError(f'Expected 1080x1920 frame {f}')
            if str(f) not in points:
                continue
            name,x,y,aperture = points[str(f)]
            green = np.frombuffer(raw,dtype=np.uint8).reshape(1920,1080)
            strip = green[y-50:y+50,x-5:x+5]
            if strip.shape!=(100,10):
                raise ValueError(f'Mouth off screen at frame {f}')
            rows.setdefault(name,[]).append((aperture,(strip<68).sum()/10))
        if proc.stdout.read(1) or proc.wait():
            raise ValueError('Unexpected frame count or decoder failure')
    summary = {}
    for name,pairs in rows.items():
        opening,dark = np.array(pairs).T
        small,large = dark[opening<.12],dark[opening>.75]
        if not len(small) or not len(large) or not dark.std():
            raise ValueError(f'Insufficient mouth movement for {name}')
        corr = float(np.corrcoef(opening,dark)[0,1])
        if corr<.65:
            raise ValueError(f'Check {name} mouth visibility and timing ({corr:.2f})')
        summary[name] = dict(frames=len(pairs),correlation=round(corr,3),
                             narrowMedianPx=float(np.median(small)),openMedianPx=float(np.median(large)))
    return summary


def check(plan, movie):
    import subprocess
    from tempfile import TemporaryDirectory
    from shot_render import BLENDER, ROOT

    data = json.loads(plan.read_text())
    with TemporaryDirectory(dir=ROOT/'tmp') as folder:
        output = Path(folder)/'mouths.json'
        subprocess.run([BLENDER,'-b','--factory-startup','--python-exit-code','1',
                        '-P',str(Path(__file__).resolve()),'--',str(plan),str(output)],
                       check=True,stdout=sys.stderr)
        summary = measure(movie,data['frames'],json.loads(output.read_text()))
    if set(summary)!=set(data['cast']):
        raise ValueError('Missing speaker')
    return summary


if __name__=='__main__':
    if '--' in sys.argv:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        project_mouths(*map(Path,sys.argv[sys.argv.index('--')+1:]))
    else:
        print(json.dumps(check(*map(Path,sys.argv[1:])),indent=2))
