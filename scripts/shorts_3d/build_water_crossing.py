import sys
from pathlib import Path
import bpy
import json

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lake_detail import geology,harbor,lamps
from engine.daylight import setup_light
from engine.mesh import solid, group
from lake_site import surroundings,crossing,road,alternatives
from lake_traffic import car,yacht
from lake_shots import pose


def setup(preview):
    s=setup_light(preview)
    scape,rotors=surroundings()
    front=bpy.data.objects['Front sea']
    frame,near,tray=crossing()
    formation=geology()
    launch=harbor()
    lamps(tray)
    trial,leaf=alternatives()
    roadway,key=road()
    pool=group('Trial water')
    solid('Below trial',(0,0,-.31),(780,13,.62),'lake',pool)
    water=group('Channel water')
    solid('Water body',(0,0,1.159),(18,13,2.318),'water',water)
    solid('Wavelets',(0,0,2.332),(18,13,.036),'lake',water)
    boat,wake=yacht()
    cars=[car(k) for k in ['yellow','red','white','blue','red','white','blue','white']]
    return s,dict(rotors=rotors,formation=formation,launch=launch,scape=scape,front=front,frame=frame,near=near,tray=tray,trial=trial,
                  leaf=leaf,road=roadway,key=key,pool=pool,water=water,boat=boat,wake=wake,cars=cars)


def evaluate(s,rig,f,e):
    s.frame_set(f)
    pose(s,rig,f,e)
    bpy.context.view_layer.update()
    if 1291<=f<=1440:
        from mathutils import Vector
        eye=s.camera.location
        target=rig['cars'][0].location+Vector((0,0,.85))
        graph=bpy.context.evaluated_depsgraph_get()
        hit,_,_,_,obj,_=s.ray_cast(graph,eye,(target-eye).normalized())
        if not hit or obj.original.parent!=rig['cars'][0]:
            raise ValueError(f'Chase camera loses the yellow car at {f}')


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
