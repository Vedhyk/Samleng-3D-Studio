"""Run in Blender with -- pool|cabin theme out start end or -- ... stills."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from build_world import world

kind,theme,dest,*args=sys.argv[sys.argv.index('--')+1:]
scene,cam,target,M=world(int(theme))
if kind=='pool':
    from build_pool import build
elif kind=='cabin':
    from build_cabin import build
else:
    raise ValueError(kind)
build(M,cam,target)
folder=Path(dest)
folder.mkdir(parents=True,exist_ok=True)
if args[0]=='stills':
    scene.render.resolution_percentage=50
    scene.eevee.taa_render_samples=8
    for f in [15,165,305,490,650,790,945,1090,1190]:
        scene.frame_set(f)
        scene.render.filepath=str(folder/f'still_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
else:
    scene.frame_start,scene.frame_end=map(int,args)
    scene.render.filepath=str(folder/'frame_')
    bpy.ops.render.render(animation=True)
