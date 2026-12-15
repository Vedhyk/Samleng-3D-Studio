"""Build a schematic, seekable model of the Lagena school move."""
from pathlib import Path
import sys,json,bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine.daylight import setup_light
from school_city import palette,school,district
from school_cast import flatbed,child,course
from school_feet import supports
from school_action import pose
from lake_traffic import car
from engine.mesh import solid

def setup(preview):
    s=setup_light(preview)
    palette()
    district()
    root=school()
    bpy.data.objects['Noon'].rotation_euler=(.81,-.45,.1)
    bpy.data.objects['Noon'].data.energy=4.4
    bpy.data.objects['Noon'].data.color=(1,.884,.744)
    s.camera.name='School tour'
    traffic=[car(k) for k in ["red","white","blue","yellow","white","red"]]
    curb=solid("Original plinth",(0,6,.85),(36.45,12.22,1.7),"concrete")
    return s,dict(traffic=traffic,curb=curb,school=root,feet=supports(root),truck=flatbed(),cast=child(),guide=course())

def evaluate(s,rig,f,e):
    s.frame_set(f)
    pose(s,rig,f,e)
    bpy.context.view_layer.update()
    if 961<=f<=1260 or 1261<=f<=1410:
        name='Gold shoe' if f<=1110 else 'Blue shoe' if f<=1260 else 'Door panel'
        obj=bpy.data.objects[name]
        direction=(obj.matrix_world.translation-s.camera.location).normalized()
        hit,_,_,_,got,_=s.ray_cast(bpy.context.evaluated_depsgraph_get(),s.camera.location,direction)
        if not hit or got.original!=obj:
            raise ValueError(f'{name} occluded at {f} by {got}')

def main():
    path,folder,frames,*opts=sys.argv[sys.argv.index('--')+1:]
    data=json.loads(Path(path).read_text())
    s,rig=setup('--preview' in opts)
    s.frame_end=data['frames']
    for f in json.loads(Path(frames).read_text()):
        evaluate(s,rig,f,data['events'])
        s.render.filepath=str(Path(folder)/f'frame_{f:04d}.jpg')
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    main()
