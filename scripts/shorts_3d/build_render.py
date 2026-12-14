"""Create reusable clean picture masters from complete Blender sequences."""
import concurrent.futures
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'tmp'/'complete-builds'
BLENDER=shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'
SCENE=Path(__file__).with_name('build_scene.py')

def run(cmd,**kw):
    return subprocess.run(list(map(str,cmd)),check=True,**kw)

def progress(stage,percent):
    print(f'{percent}|{stage}',flush=True)

def frame_order(kind):
    if kind=='pool':
        # The replay boundary is a consecutive pair of frames from the same shot.
        return [*range(41,91),*range(1151,1201),*range(91,1151),*range(1,41)]
    if kind=='cabin':
        return [*range(1151,1201),*range(1,1151)]
    raise ValueError(kind)

def cache_for(kind):
    digest=hashlib.sha256()
    for name in ['build_scene.py','build_world.py',f'build_{kind}.py','pool_full_50s.py','pool_materials.py']:
        digest.update(SCENE.with_name(name).read_bytes())
    digest.update(str(frame_order(kind)).encode())
    for f in sorted((ROOT/'tmp/pbr_assets').glob('*')):
        if f.is_file() and f.suffix in ('.jpg','.exr'):
            digest.update(f.read_bytes())
    return BASE/f'{kind}-{digest.hexdigest()[:16]}'

def verify_picture(path):
    count=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
                                  'stream=nb_frames','-of','csv=p=0',str(path)],text=True)
    if count.strip()!='1200':
        raise ValueError('Incomplete clean master')
    run(['ffmpeg','-xerror','-loglevel','error','-i',path,'-f','null','-'])

def assemble(kind,frames,cache):
    cache.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as scratch:
        seq=Path(scratch)
        for i,f in enumerate(frame_order(kind)):
            src=frames/f'frame_{f:04d}.png'
            if not src.is_file() or not src.stat().st_size:
                raise ValueError(f'Blender did not produce frame {f}')
            (seq/f'{i:04d}.png').symlink_to(src.resolve())
        run(['ffmpeg','-xerror','-loglevel','error','-framerate','30','-i',seq/'%04d.png',
             '-vf','scale=out_color_matrix=bt709,format=yuv420p','-color_primaries','bt709',
             '-color_trc','bt709','-colorspace','bt709','-c:v','libx264','-threads','5',
             '-crf','14','-preset','fast',seq/'picture.mp4'])
        verify_picture(seq/'picture.mp4')
        (seq/'picture.mp4').replace(cache/'picture.mp4')

def picture(kind):
    cache=cache_for(kind)
    master=cache/'picture.mp4'
    if master.exists():
        progress('Checking saved 3D frames',20)
        try:
            verify_picture(master)
            return master
        except (ValueError,subprocess.CalledProcessError):
            progress('Rebuilding incomplete frames',20)
    assets=ROOT/'tmp/pbr_assets'
    for file in ['sky.exr']+[f'{mat}_{channel}.jpg' for mat in ('grass','soil','wood','concrete','tile')
                              for channel in ('diff','nor','rough')]:
        if not (assets/file).is_file():
            raise FileNotFoundError(f'Missing 3D texture tmp/pbr_assets/{file}. See the Samleng 3D setup guide.')
    cache.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as scratch:
        frames=Path(scratch)
        cmd=[BLENDER,'-b','-t','3','--python-exit-code','1','-P',SCENE,'--',kind,
             0 if kind=='pool' else 2,frames]
        def render(*args):
            with (cache/f'blender-{args[0]}.log').open('w') as log:
                run(cmd+list(args),stdout=log,stderr=subprocess.STDOUT)
        progress('Rendering nine construction previews',21)
        render('stills')
        run(['ffmpeg','-y','-v','error','-pattern_type','glob','-i',frames/'still_*.png',
             '-vf','scale=270:480,tile=3x3','-frames:v','1',cache/'stills.jpg'])
        if len(list(frames.glob('still_*.png')))!=9:
            raise ValueError('Incomplete scene preview')
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            tasks=[pool.submit(render,a,a+299) for a in (1,301,601,901)]
            while tasks:
                done,tasks=concurrent.futures.wait(tasks,timeout=3,return_when=concurrent.futures.FIRST_COMPLETED)
                for task in done: task.result()
                n=len(list(frames.glob('frame_*.png')))
                progress(f'Rendering frame {n} of 1200',22+n*51//1200)
        progress('Preparing the clean picture master',74)
        assemble(kind,frames,cache)
    return master
