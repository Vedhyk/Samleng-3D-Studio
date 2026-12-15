"""Content-addressed, resumable EEVEE frame renderer for explicit editorial plans."""
import concurrent.futures
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BLENDER = shutil.which('blender') or '/opt/homebrew/bin/blender'


def fingerprint(files, settings):
    digest = hashlib.sha256(json.dumps(settings, sort_keys=True).encode())
    for file in sorted(set(map(Path, files))):
        digest.update(file.name.encode())
        digest.update(hashlib.sha256(file.read_bytes()).digest())
    return digest.hexdigest()[:20]


def valid(path, size):
    from PIL import Image
    try:
        with Image.open(path) as image:
            if image.format != 'JPEG' or image.size != size:
                return False
            image.load()
        return True
    except (OSError, ValueError):
        return False


def picture_plan(data):
    """Opt-in builders receive only this data, both for hashing and rendering."""
    contract=data['production'].get('render_contract')
    if contract is None:
        return data
    if contract=='dialogue-v1':
        return {k:data[k] for k in ('fps','frames','events','holds','lip_sync')}
    if contract!='events-v1':
        raise ValueError(f'Unknown render contract {contract}')
    return {field:data[field] for field in ('fps','frames','events','holds')}


def render(plan, builder, folder, preview, deps, workers=2, selected=None):
    data=json.loads(plan.read_text())
    size=(540,960) if preview else (1080,1920)
    version=subprocess.check_output([BLENDER,'--version'],text=True).splitlines()[:5]
    visual=picture_plan(data)
    key=fingerprint([builder,*deps],dict(plan=visual,size=size,version=version))
    dest=folder/key
    dest.mkdir(exist_ok=True,parents=True)
    if visual is not data:
        plan=dest/'picture.json'
        plan.write_text(json.dumps(visual,sort_keys=True))
    def image(f):
        return dest/f'frame_{f:04d}.jpg'
    expected=range(1,data['frames']+1)
    held={f:a for a,b in data.get('holds',[]) for f in range(a+1,b+1)}
    if selected is not None:
        if not preview or not selected or any(f not in expected for f in selected):
            raise ValueError('Select valid preview frames')
        expected=sorted(set(selected))
    sources=sorted({held.get(f,f) for f in expected})
    missing=[f for f in sources if not valid(image(f),size)]
    def worker(index):
        frames=missing[index::workers]
        if not frames:
            return
        selection=dest/f'work_{index}.json'
        selection.write_text(json.dumps(frames))
        with (dest/f'worker_{index}.log').open('w') as log:
            subprocess.run([BLENDER,'-b','--factory-startup','-t','4','--python-exit-code','1',
                            '-P',str(builder),'--',str(plan),str(dest),str(selection),
                            *(['--preview'] if preview else [])],check=True,cwd=ROOT,
                           stdout=log,stderr=subprocess.STDOUT)
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        list(pool.map(worker,range(workers)))
    if any(not valid(image(f),size) for f in missing):
        raise ValueError('Missing, corrupt or wrong-sized render')
    copies=[f for f in expected if f in held]
    for f in copies:
        shutil.copyfile(image(held[f]),image(f))
    if any(not valid(image(f),size) for f in copies):
        raise ValueError('Missing, corrupt or wrong-sized frame')
    stats=folder/'frames.json' if selected is None else dest/'draft.json'
    stats.write_text(json.dumps(dict(path=str(dest),signature=key,
                                       rendered=len(missing),expected=len(expected))))
    return dest
