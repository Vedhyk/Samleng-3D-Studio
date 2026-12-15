"""Alpine night race. Keep the Phase 4 camera, physical clock and gate tests."""
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_race as race
from race_valley import dress
from race_clock import clock, TRACKS


def practical(scene, name, color, size):
    data = bpy.data.lights.new(name,'POINT')
    data.energy = 0
    data.color = color
    data.shadow_soft_size = size
    data.use_shadow = False
    lamp = bpy.data.objects.new(name,data)
    scene.collection.objects.link(lamp)
    return lamp


def setup(preview):
    scene,rig = race.setup(preview)
    dress(scene)
    for i,(_,gate) in enumerate(rig):
        color = ((.04,.43,1),(1,.32,.023))[i]
        practical(scene,'Lane wash '+str(i),color,.29)
        light = practical(scene,'Signal spill '+str(i),(.11,1,.51),.18)
        light.location = gate.location
        light.location.y -= .14
    return scene,rig


def evaluate(scene,rig,frame,events):
    race.evaluate(scene,rig,frame,events)
    t,delay = clock(frame,events)
    for i,(ball,gate) in enumerate(rig):
        # A moving pool of light beneath the lane follows the ball on the illuminated rail.
        light = scene.objects['Lane wash '+str(i)]
        light.location = ball.location
        light.location.z -= .43
        light.location.y -= .29
        light.data.energy = 4.5
        on = t-i*delay >= TRACKS[i].finish-1e-9
        assert on == (gate.data.materials[0].name=='lit')
        scene.objects['Signal spill '+str(i)].data.energy = 5 if on else 0


if __name__=='__main__':
    plan,out,selection,*flags = sys.argv[sys.argv.index('--')+1:]
    events = json.loads(Path(plan).read_text())['events']
    scene,rig = setup('--preview' in flags)
    scene.frame_end = events['end']
    if '--check' in flags:
        race.check(scene,rig,events,evaluate)
    else:
        for f in json.loads(Path(selection).read_text()):
            evaluate(scene,rig,f,events)
            scene.render.filepath = str(Path(out)/f'frame_{f:04d}.jpg')
            bpy.ops.render.render(write_still=True)
