"""Modular Blender builder for the Jewel Changi Rain Vortex engineering explainer."""
import json
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jewel_art import clean_scene, ensure_group, make_materials, setup_lighting
from jewel_dome import build_dome, build_skytrain, build_terraces_and_concourse
from jewel_hydraulics import build_effects_and_props, build_hydraulics
from jewel_shots import pose


def setup(preview=False):
    scene = clean_scene()
    lights = setup_lighting(scene, preview=preview)
    mats = make_materials()
    root = ensure_group('JewelRoot')

    dome = build_dome(mats, root)
    terraces = build_terraces_and_concourse(mats, root)
    skytrain = build_skytrain(mats, root)
    hyd = build_hydraulics(mats, root)
    fx = build_effects_and_props(mats, root)

    rig = {
        'root': root,
        'lights': lights,
        'dome': dome,
        'terraces': terraces,
        'skytrain': skytrain,
        'hyd': hyd,
        'fx': fx,
    }
    return scene, rig


def evaluate(scene, rig, f, events):
    scene.frame_set(f)
    pose(scene, rig, f, events)
    bpy.context.view_layer.update()


def main():
    path, folder, frames_path, *opts = sys.argv[sys.argv.index('--') + 1:]
    data = json.loads(Path(path).read_text())
    scene, rig = setup('--preview' in opts)
    scene.frame_end = data['frames']
    for f in json.loads(Path(frames_path).read_text()):
        evaluate(scene, rig, f, data['events'])
        scene.render.filepath = str(Path(folder) / f'frame_{f:04d}.jpg')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
