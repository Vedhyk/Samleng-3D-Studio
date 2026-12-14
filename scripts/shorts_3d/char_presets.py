"""Reusable CC0 3D character, pet, glTF prop, and 3D diegetic label helpers for Samleng Shorts."""
import math
from pathlib import Path
import bpy
from mathutils import Vector
from build_world import keys, show

ROOT = Path(__file__).resolve().parents[2]


def set_back_easing(obj):
    if not obj.animation_data or not obj.animation_data.action:
        return
    for layer in getattr(obj.animation_data.action, 'layers', []):
        for strip in getattr(layer, 'strips', []):
            for bag in getattr(strip, 'channelbags', []):
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'BACK'
                        kp.easing = 'EASE_OUT'


def add_3d_label(text, xyz, rot_deg, size, mat, start_f, end_f):
    bpy.ops.object.text_add(location=xyz)
    obj = bpy.context.object
    obj.data.body = text
    obj.data.align_x = 'CENTER'
    obj.data.size = size
    obj.data.extrude = 0.028
    obj.data.bevel_depth = 0.006
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.append(mat)
    show(obj, start_f, end_f)
    keys(obj, 'scale', (start_f, (0.01, 0.01, 0.01)), (start_f + 10, (1, 1, 1)),
         (end_f - 6, (1, 1, 1)), (end_f, (0.01, 0.01, 0.01)))
    set_back_easing(obj)
    return obj


def _normalize_import(added, target_xyz, target_height, rot_z_deg, start_f, end_f, slide_offset):
    meshes = [o for o in added if o.type == 'MESH']
    if not meshes:
        return None
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    min_v = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    max_v = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    scale = target_height / max(1e-4, max_v.z - min_v.z)
    pivot = bpy.data.objects.new('PresetPivot', None)
    bpy.context.scene.collection.objects.link(pivot)
    center = Vector(((min_v.x + max_v.x) * 0.5, (min_v.y + max_v.y) * 0.5, min_v.z))
    for o in added:
        if o.parent is None:
            o.parent = pivot
            o.location = (o.location - center) * scale
            o.scale = tuple(s * scale for s in o.scale)
    pivot.location = target_xyz
    pivot.rotation_euler = (0, 0, math.radians(rot_z_deg))
    for o in meshes:
        show(o, start_f)
    if slide_offset:
        keys(pivot, 'location', (start_f, Vector(target_xyz) + Vector(slide_offset)), (end_f, Vector(target_xyz)))
        set_back_easing(pivot)
    return pivot


def import_gltf_prop(name, target_xyz, target_height, rot_z_deg, start_f, end_f, slide_offset):
    gltf_path = ROOT / 'tmp' / 'pbr_models' / name / f'{name}.gltf'
    if not gltf_path.is_file():
        return None
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(gltf_path))
    added = [o for o in bpy.context.scene.objects if o not in before]
    return _normalize_import(added, target_xyz, target_height, rot_z_deg, start_f, end_f, slide_offset)


def spawn_character(preset, clip_hint, target_xyz, target_height, rot_z_deg, start_f, end_f,
                    slide_offset=(0, -1.8, 0), walk_end_xyz=None, walk_end_f=None):
    """Import a CC0 rigged cartoon character/pet preset and loop its built-in animation clip (Blender 5.3 action_slot)."""
    glb_path = ROOT / 'tmp' / 'char_presets' / f'{preset}.glb'
    if not glb_path.is_file():
        return None
    before_objs = set(bpy.context.scene.objects)
    before_acts = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    added = [o for o in bpy.context.scene.objects if o not in before_objs]
    new_acts = [a for a in bpy.data.actions if a not in before_acts]

    arm = next((o for o in added if o.type == 'ARMATURE'), None)
    if arm and new_acts:
        chosen = next((a for a in new_acts if clip_hint.lower() in a.name.lower()), new_acts[0])
        arm.animation_data_create()
        arm.animation_data.action = None
        for tr in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(tr)
        track = arm.animation_data.nla_tracks.new()
        track.name = chosen.name
        strip = track.strips.new(chosen.name, 1, chosen)
        if hasattr(strip, 'action_slot') and getattr(chosen, 'slots', None):
            strip.action_slot = chosen.slots[0]
        strip.repeat = 80.0

    pivot = _normalize_import(added, target_xyz, target_height, rot_z_deg, start_f, end_f, slide_offset)
    if pivot and walk_end_xyz and walk_end_f:
        keys(pivot, 'location', (end_f, Vector(target_xyz)), (walk_end_f, Vector(walk_end_xyz)))
    return pivot


def pressing_finger(skin,nail):
    """Rounded index fingertip entering from camera right, with the hand out of frame."""
    import math
    root=bpy.data.objects.new('PressIndex',None)
    bpy.context.scene.collection.objects.link(root)
    for name,pos,scale,mat in [('Finger',(.53,0,.134),(.59,.093,.102),skin),
                               ('Nail',(.095,0,.121),(.081,.057,.022),nail)]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=pos)
        obj=bpy.context.object
        obj.name,obj.scale,obj.parent=name,scale,root
        obj.rotation_euler.y=-math.radians(8)
        obj.data.materials.append(mat)
        for p in obj.data.polygons:
            p.use_smooth=True
    return root
