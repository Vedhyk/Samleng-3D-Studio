"""Blender preflight for an opaque landmark that must remain visible through a shot."""
import argparse
import importlib
import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def check(scene, root, local, margin):
    graph = bpy.context.evaluated_depsgraph_get()
    camera = scene.camera.evaluated_get(graph)
    point = root.evaluated_get(graph).matrix_world @ local
    uv = world_to_camera_view(scene, camera, point)
    if not camera.data.clip_start < uv.z < camera.data.clip_end:
        return 'outside camera depth range'
    if not (margin <= uv.x <= 1-margin and margin <= uv.y <= 1-margin):
        return f'outside framing margin at ({uv.x:.3f}, {uv.y:.3f})'

    # Start at the near clipping plane, including for an orthographic camera.
    if camera.data.type == 'ORTHO':
        forward = camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        eye = point - forward * uv.z
    elif camera.data.type == 'PERSP':
        eye = camera.matrix_world.translation
    else:
        raise ValueError('Use a perspective or orthographic camera')
    origin = eye.lerp(point, camera.data.clip_start / uv.z)
    direction = (point-origin).normalized()
    for _ in range(64):
        distance = (point-origin).dot(direction)
        if distance < 0:
            break
        hit, pos, _, _, obj, _ = scene.ray_cast(graph, origin, direction, distance=distance+1e-5)
        if not hit:
            break
        if obj.hide_render:
            origin = pos + direction * 1e-4
            continue
        ancestor = obj.original
        while ancestor is not None:
            if ancestor == root:
                return None
            ancestor = ancestor.parent
        return f'blocked by {obj.name}'
    return 'no visible mesh hit at landmark'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('shot')
    parser.add_argument('object', help='Unique mesh or assembly root in the scene')
    parser.add_argument('--point', type=float, nargs=3, action='append',
                        help='Local XYZ within the intended solid. Repeat for more landmarks.')
    parser.add_argument('--margin', type=float, default=0)
    parser.add_argument('--range', type=int, nargs=2, metavar=('FIRST','LAST'))
    parser.add_argument('--loaded', action='store_true', help='Evaluate the already opened .blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    data = json.loads(args.plan.read_text())
    shots = {s['shot']: s for s in data['shots']}
    if args.shot not in shots:
        parser.error(f'Choose a shot from {list(shots)}')
    shot = shots[args.shot]
    first, last = args.range or (shot['first'], shot['last'])
    if not shot['first'] <= first <= last <= shot['last'] or not 0 <= args.margin < .5:
        parser.error('Use an inclusive interval inside the shot and a margin in [0, 0.5)')

    if args.loaded:
        scene = bpy.context.scene
        if not bpy.data.filepath or first < scene.frame_start or last > scene.frame_end:
            parser.error('Load a keyed Blender file covering this interval')
        evaluate = scene.frame_set
    else:
        src = Path.cwd() / 'scripts/shorts_3d'
        builder = data['production']['builder']
        if not builder.startswith('build_') or not builder.endswith('.py') or not (
            builder[:-3].isidentifier() and (src / builder).is_file()
        ):
            parser.error('Run from the project root with a local episode builder')
        sys.path.insert(0, str(src))
        module = importlib.import_module(builder[:-3])
        state = module.setup(True)
        params = state if isinstance(state, tuple) else (state,)
        scene = bpy.context.scene
        scene.frame_end = data['frames']

        def evaluate(frame):
            module.evaluate(*params, frame, data['events'])

    obj = scene.objects.get(args.object)
    if obj is None:
        parser.error(f'Unknown object {args.object!r}')
    points = [Vector(p) for p in (args.point or [(0, 0, 0)])]
    failures = []
    for f in range(first, last+1):
        evaluate(f)
        bpy.context.view_layer.update()
        for i, point in enumerate(points, 1):
            error = check(scene, obj, point, args.margin)
            if error:
                failures.append((f, i, error))
    print(f'{args.shot} / {obj.name} F{first}–{last}: {last-first+1} frames, '
          f'{len(points)} landmarks, {len(failures)} failed samples')
    if failures:
        for f, i, reason in failures[:8]:
            print(f'F{f} point {i}: {reason}')
        raise ValueError(f'Inspect F{failures[0][0]} through F{failures[-1][0]}')


if __name__ == '__main__':
    main()
