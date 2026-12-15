"""Mechanical Slot Machine explainer: events-v1 entry and Blender evaluation."""
import json
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine.mesh import group
from slot_studio import setup_studio
from slot_cabinet import build_cabinet
from slot_reels import build_reels
from slot_mechanism import build_mechanism
from slot_action import pose


def setup(preview):
    scene = setup_studio(preview)
    root = group('SlotMachineRoot')
    rig = dict(
        root=root,
        cabinet=build_cabinet(root),
        reels=build_reels(root),
        mech=build_mechanism(root),
    )
    return scene, rig


def evaluate(scene, rig, f, events):
    scene.frame_set(f)
    pose(scene, rig, f, events)
    bpy.context.view_layer.update()


def main():
    plan, out, selection, *opts = sys.argv[sys.argv.index('--') + 1:]
    data = json.loads(Path(plan).read_text())
    scene, rig = setup('--preview' in opts)
    scene.frame_end = data['frames']
    events = data['events']
    for f in json.loads(Path(selection).read_text()):
        evaluate(scene, rig, f, events)
        scene.render.filepath = str(Path(out) / f'frame_{f:04d}.jpg')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
