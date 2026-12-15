"""Run in Blender to verify cable seating, practical lighting and full-edit visibility."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bpy
from build_volt_realism import setup, evaluate
from lift_power_machine import TIE, GROOVES
from lift_power_action import sightlines
from engine.materials import M


def check():
    events = json.loads((HERE/'volt.json').read_text())['events']
    scene, rig = setup(True)
    assert scene.objects['Cab practical'].parent == rig['car']
    assert scene.objects['Rotating hub • flange and fasteners'].parent == rig['rotor']
    for key in ('jade','gold','chrome','walnut','cream','iron','red'):
        shader = M[key].node_tree.nodes['Principled BSDF']
        assert all(shader.inputs[k].is_linked for k in ('Base Color','Normal','Roughness'))
    crown = scene.objects['Crown • round rope grooves']
    for frame in (1,events['dock'],events['release'],events['stop'],events['end']):
        evaluate(scene,rig,frame,events)
        bpy.context.view_layer.update()
        for index, (leg, carrier) in enumerate(zip(rig['ropes'],('car','weight'))):
            points = [leg.matrix_world @ v.co for v in leg.data.vertices]
            assert abs(min(p.z for p in points)-rig[carrier].location.z-TIE)<1e-5
            top = [p for p in points if abs(p.z-leg.location.z)<1e-5]
            assert len(top) == len(GROOVES)*16
            for groove in range(len(GROOVES)):
                start = (97*groove+96*index)*16
                for i in range(start,start+16):
                    vertex = crown.matrix_world @ crown.data.vertices[i].co
                    assert min((p-vertex).length for p in top)<1e-5
    sightlines(scene,rig,events)


if __name__ == '__main__':
    check()
