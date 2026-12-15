"""Kai and Mia performing the measured dialogue cut of the summit race."""
from pathlib import Path
import json
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_duel as duel
from engine.face_speech import attach, articulate
from engine.acting import reaction

NAMES = ('Kai','Mia')


def setup(preview, lip_sync):
    tracks = lip_sync['tracks']
    if set(tracks)!=set(NAMES) or len(tracks['Kai'])!=len(tracks['Mia']):
        raise ValueError('Expected equal length Kai and Mia tracks')
    scene,(lanes,actors) = duel.setup(preview)
    for name,actor in zip(NAMES,actors):
        attach(scene,actor,name,tracks[name])
    return scene,(lanes,actors)


def evaluate(scene,rig,f,e):
    duel.evaluate(scene,rig,f,e)
    for i,actor in enumerate(rig[1]):
        articulate(actor,scene.objects[NAMES[i]+' speech'],f,i)


def check_frame(scene,rig,f,e):
    from motion_probe import hits
    evaluate(scene,rig,f,e)
    if not reaction(f,e):
        return
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    mouths = [scene.objects[name+' speech'] for name in NAMES]
    assert sum(not m.hide_render for m in mouths)<=1
    for obj in mouths:
        if not obj.hide_render:
            target = obj.matrix_world @ obj.data.vertices[33].co
            assert hits(scene,graph,obj,target),(f,obj.name)


if __name__=='__main__':
    plan,out,selection,*flags = sys.argv[sys.argv.index('--')+1:]
    data = json.loads(Path(plan).read_text())
    scene,rig = setup('--preview' in flags,data['lip_sync'])
    scene.frame_end = data['frames']
    if '--check' in flags:
        duel.check(scene,rig,data['events'],check_frame)
    else:
        for f in json.loads(Path(selection).read_text()):
            evaluate(scene,rig,f,data['events'])
            scene.render.filepath = str(Path(out)/f'frame_{f:04d}.jpg')
            bpy.ops.render.render(write_still=True)
