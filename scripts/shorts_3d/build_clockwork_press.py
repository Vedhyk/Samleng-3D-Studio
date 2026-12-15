"""Shot-local periodic poses. Reuse only identical camera, geometry and lighting."""
import json
import math
import shutil
import sys
from pathlib import Path
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from product_settings import configure_fast_eevee
from lookdev import product_camera
from press_parts import assemble,pose
from press_studio import studio,guard


def setup(preview):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='BLENDER_EEVEE'
    s.render.fps=30
    configure_fast_eevee(s,preview)
    s.render.use_motion_blur=False
    s.world=bpy.data.worlds.new('North windows')
    s.world.color=(.28,.34,.42)
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.camera=bpy.data.objects.new('Lens',bpy.data.cameras.new('Lens'))
    s.collection.objects.link(s.camera)
    m=studio(s)
    main=assemble(m,'',.4)
    shield=guard(main[0],m)
    short=assemble(m,'Short',.2)
    return s,main,short,shield


def shot(f,e):
    if f<e['section']:
        return 0,(f-e['strike'])%60,60
    if f<e['slow']:
        return 1,(f-e['strike'])%60,60
    if f<e['tap541']:
        return 2,(f-e['tap421'])%120,120
    if f<e['tap841']:
        return 3+int(f>=751),f-e['tap541'],300
    if f<e['compare']:
        return 4,f-e['tap841'],105
    return (5 if f<1001 else 6),(f-e['proof'])%90,90


def evaluate(s,main,short,shield,f,e):
    s.frame_set(f)
    index,phase,period=shot(f,e)
    angle=math.tau*phase/period
    main[0].location.x=1 if index>=5 else 0
    short[0].location.x=-1 if index>=5 else -25
    shield.location.x=0 if index==0 else 25
    for rig in (main,short):
        pose(rig,angle)
        rig[4].location.y=0 if index>=5 else 40
        rig[5].location.y=-.455 if index>=5 else 40
        if 606<=f<=645 and math.sin(angle)<0:
            raise ValueError('Ram must rise during the lift cue')
        if 756<=f<=840 and math.sin(angle)>0:
            raise ValueError('Ram must descend through the downstroke cue')
    if f in (e['strike'],e['tap421'],e['proof']):
        assert abs(main[2].location.z+.4)<1e-6
        assert abs(short[2].location.z+.2)<1e-6
    cameras=[
        ((2.2,-8,.6),(0,-.14,-.55),2.63),
        ((0,-8,-.52),(0,-.15,-.52),2.49),
        ((0,-6,0),(0,-.15,0),1.56),
        ((-2.9,-8,.72),(0,-.15,-.58),2.72),
        ((1.5,-6,-.49),(0,-.15,-.52),2.30),
        ((0,-10,0),(0,-.15,-.30),3.60),
        ((0,-12,-.72),(0,-.15,-.72),4.24)]
    product_camera(s,*cameras[index])
    bpy.context.view_layer.update()


def main():
    plan,out,selection,*opts=sys.argv[sys.argv.index('--')+1:]
    data=json.loads(Path(plan).read_text())
    state=setup('--preview' in opts)
    s=state[0]
    s.frame_end=data['frames']
    events=data['events']
    saved={}
    for f in json.loads(Path(selection).read_text()):
        evaluate(*state,f,events)
        key=shot(f,events)
        target=Path(out)/f'frame_{f:04d}.jpg'
        if key in saved:
            shutil.copyfile(saved[key],target)
        else:
            s.render.filepath=str(target)
            bpy.ops.render.render(write_still=True)
            saved[key]=target


if __name__=='__main__':
    main()
