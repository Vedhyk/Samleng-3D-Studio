"""Lift Power. Render only the specified frames of the independent episode."""
import json
from pathlib import Path
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine.mesh import solid, Batch
from lift_power_hotel import studio, tower, circuit, FLOORS
from lift_power_machine import car, stack, suspension, traction, trolley
from lift_power_action import pose, sightlines


def setup(preview):
    scene = studio(preview)
    tower()
    rig = {'wire':circuit(), 'weight':stack()}
    rig['car'],rig['arrow'] = car()
    for carrier in ('car','weight'):
        suspension(rig[carrier])
    rig['rotor'],rig['ropes'],rig['marks'] = traction()
    rig['cart'],rig['wheels'],rig['landing'] = trolley(rig['car'])
    rig['sparks'] = [solid('Outbound spark' if i==0 else 'Pulse',(0,0,0),
                           (.286,.11,.112),'neon',bevel=.042) for i in range(6)]
    chevron = Batch()
    for side in (-1,1):
        chevron.box((.12,0,side*.072),(.255,.095,.082),'neon',(0,side*.77,0))
    rig['tips'] = [chevron.make('To building',bevel=.017) for i in rig['sparks']]
    rig['branches'] = [solid('Suite feed',(0,-1.437,h),(.181,.12,.122),'neon',bevel=.037)
                       for h in FLOORS]
    return scene,rig


def evaluate(scene,rig,f,e):
    scene.frame_set(f)
    pose(scene,rig,f,e)


def main(make_scene=setup):
    plan,folder,selection,*flags = sys.argv[sys.argv.index('--')+1:]
    data = json.loads(Path(plan).read_text())
    scene,rig = make_scene('--preview' in flags)
    scene.frame_end = data['frames']
    if '--check-sightlines' in flags:
        sightlines(scene,rig,data['events'])
        return
    for frame in json.loads(Path(selection).read_text()):
        evaluate(scene,rig,frame,data['events'])
        scene.render.filepath = str(Path(folder)/f'frame_{frame:04d}.jpg')
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    main()
