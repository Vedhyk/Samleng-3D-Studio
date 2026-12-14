"""Rigged humanoid GLB characters with clean PBR skin/shirt/denim zones, anchored 3D hair, and skeletal bone animation."""
import math
import os
import bpy
from mathutils import Vector
from studio import _try, hex_rgba, make_mat, set_interp

LIB_ROOT = os.environ.get("S3D_LOWPOLY_LIBRARY") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "lowpoly-library")


def _build_zackd_human_material(name, shirt_hex, skin_hex="#F2C2A2", pants_hex="#2B3A4D", long_sleeve=False):
    """Creates a clean seamless PBR material splitting Head/Hands (skin), Torso/Sleeves (shirt), and Legs (pants) in Object space."""
    mat = bpy.data.materials.new(name=f"HumanPBR_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.42
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.32

    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex.outputs["Object"], sep.inputs["Vector"])

    # Pants (z < 0.96) vs Shirt (0.96 <= z <= 1.47) vs Head/Neck Skin (z > 1.47)
    gt_pants = nt.nodes.new("ShaderNodeMath")
    gt_pants.operation = "GREATER_THAN"
    gt_pants.inputs[1].default_value = 0.96
    nt.links.new(sep.outputs["Z"], gt_pants.inputs[0])

    gt_neck = nt.nodes.new("ShaderNodeMath")
    gt_neck.operation = "GREATER_THAN"
    gt_neck.inputs[1].default_value = 1.52
    nt.links.new(sep.outputs["Z"], gt_neck.inputs[0])

    # Forearms & hands outside |x| > sleeve_cut -> skin
    abs_x = nt.nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["X"], abs_x.inputs[0])

    gt_arm = nt.nodes.new("ShaderNodeMath")
    gt_arm.operation = "GREATER_THAN"
    gt_arm.inputs[1].default_value = 0.64 if long_sleeve else 0.36
    nt.links.new(abs_x.outputs["Value"], gt_arm.inputs[0])

    is_skin = nt.nodes.new("ShaderNodeMath")
    is_skin.operation = "MAXIMUM"
    nt.links.new(gt_neck.outputs["Value"], is_skin.inputs[0])
    nt.links.new(gt_arm.outputs["Value"], is_skin.inputs[1])

    mix_body = nt.nodes.new("ShaderNodeMix")
    mix_body.data_type = "RGBA"
    mix_body.inputs[6].default_value = hex_rgba(pants_hex)
    mix_body.inputs[7].default_value = hex_rgba(shirt_hex)
    nt.links.new(gt_pants.outputs["Value"], mix_body.inputs[0])

    mix_final = nt.nodes.new("ShaderNodeMix")
    mix_final.data_type = "RGBA"
    mix_final.inputs[7].default_value = hex_rgba(skin_hex)
    nt.links.new(is_skin.outputs["Value"], mix_final.inputs[0])
    nt.links.new(mix_body.outputs[2], mix_final.inputs[6])
    nt.links.new(mix_final.outputs[2], bsdf.inputs["Base Color"])
    return mat


def _attach_hair(armature, hair_glb, hair_hex, name):
    if not hair_glb:
        return None
    fp = os.path.join(LIB_ROOT, "characters", "hair", hair_glb)
    if not os.path.exists(fp):
        return None
    before = set(bpy.data.objects)
    _try(bpy.ops.import_scene.gltf, filepath=fp)
    added = [o for o in (set(bpy.data.objects) - before) if o.type == "MESH"]
    m_hair = make_mat(f"HairMat_{name}", hair_hex, roughness=0.45)

    head_bone = armature.data.bones.get("Head")
    for h in added:
        _try(bpy.ops.object.shade_smooth)
        h.data.materials.clear()
        h.data.materials.append(m_hair)
        # Re-center hair mesh geometry around its own bounding box center so it sits cleanly on Head bone
        pts = [Vector(c) for c in h.bound_box]
        center = sum(pts, Vector((0, 0, 0))) / 8.0
        for v in h.data.vertices:
            v.co -= center
        h.data.update()
        if head_bone:
            h.parent = armature
            h.parent_type = "BONE"
            h.parent_bone = "Head"
            h.matrix_parent_inverse.identity()
            h.location = (0.0, 0.08, -0.025)
            h.rotation_euler = (0.0, 0.0, math.radians(180))
            h.scale = (1.14, 1.14, 1.14)
    return added


def build_character(name, shirt_hex, hair_hex="#4A2E1B", skin_hex="#F2C2A2", style="boy", loc=(0, 0, 0), rot_z=0):
    """Loads rigged humanoid GLB with seamless PBR color-coding, anchored 3D hair, and direct pose-bone animation."""
    is_girl = style == "girl"
    glb_name = "base_f_grey.glb" if is_girl else "base_m_grey.glb"
    hair_map = {"boy": "hair_simpleparted.glb", "spiky": "hair_buzzed.glb", "girl": "hair_long.glb", "hoodie": "hair_buzzed.glb"}

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(LIB_ROOT, "characters", glb_name))
    added = list(set(bpy.data.objects) - before)

    armature = next((o for o in added if o.type == "ARMATURE"), None)
    for o in list(added):
        if o.type == "MESH" and "Icosphere" in o.name:
            bpy.data.objects.remove(o, do_unlink=True)
            added.remove(o)

    root = bpy.data.objects.new(f"Char_{name}", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = loc
    root.rotation_euler = (0, 0, math.radians(rot_z))

    if armature:
        armature.name = f"Arm_{name}"
        armature.parent = root
        # Lower slightly so character sits naturally at the 0.74m desk
        armature.location = (0, 0.06, -0.34)
        armature.rotation_euler = (0, 0, math.radians(180))
        armature.scale = (0.94, 0.94, 0.94) if is_girl else (1.0, 1.0, 1.0)
        for pb in armature.pose.bones:
            pb.rotation_mode = "XYZ"

    body_mat = _build_zackd_human_material(
        name, shirt_hex, skin_hex=skin_hex, long_sleeve=(style in ("girl", "hoodie"))
    )
    for o in added:
        if o.type == "MESH":
            _try(bpy.ops.object.shade_smooth)
            if "Superhero" in o.name or "SuperHero" in o.name:
                o.data.materials.clear()
                o.data.materials.append(body_mat)
            elif "Eyebrows" in o.name:
                o.data.materials.clear()
                o.data.materials.append(make_mat(f"Brow_{name}", hair_hex, roughness=0.45))

    if armature:
        _attach_hair(armature, hair_map.get(style), hair_hex, name)

    return {"root": root, "armature": armature}


def _kf_bone(arm, bone_name, frame, rot_deg):
    pb = arm.pose.bones.get(bone_name)
    if not pb:
        return
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)
    set_interp(arm, f'pose.bones["{bone_name}"].rotation_euler', frame, "BEZIER")


def pose_character(ch, frame, pose="rest", head_rot=(0, 0, 0), expr="neutral"):
    """Keyframes smooth seated humanoid skeletal posture + expressive upper-body acting."""
    arm = ch.get("armature")
    if not arm:
        return

    # Base seated legs
    _kf_bone(arm, "thigh_l", frame, (-82, 0, 4))
    _kf_bone(arm, "thigh_r", frame, (-82, 0, -4))
    _kf_bone(arm, "calf_l", frame, (82, 0, 0))
    _kf_bone(arm, "calf_r", frame, (82, 0, 0))

    # Head + neck turn
    hx, hy, hz = head_rot
    _kf_bone(arm, "neck_01", frame, (hx * 0.4, hy * 0.4, hz * 0.4))
    _kf_bone(arm, "Head", frame, (hx * 0.6, hy * 0.6, hz * 0.6))

    # Upper-body acting poses calibrated to Unreal bone axes (Z drops arms down, X swings forward over desk)
    poses = {
        "rest":      ((4, 0, 0),  (-18, 0, -68), (-18, 0, 68),  (0, -45, 0), (0, 45, 0)),
        "hold_note": ((8, 0, 0),  (-36, 10, -56),(-36, -10, 56),(0, -78, 0), (0, 78, 0)),
        "pass":      ((12, 0, 0), (-58, 12, -40),(-32, -8, 60), (0, -30, 0), (0, 65, 0)),
        "tug":       ((14, 0, 0), (-44, 10, -50),(-44, -10, 50),(0, -68, 0), (0, 68, 0)),
        "scheme":    ((16, 0, 0), (-42, 22, -52),(-42, -22, 52),(0, -96, 0), (0, 96, 0)),
        "open_box":  ((10, 0, 0), (-40, 8, -52), (-56, -16, 38),(0, -60, 0), (0, 38, 0)),
        "laugh":     ((-8, 0, 0), (-30, 16, -60),(-46, -18, 48),(0, -82, 0), (0, 74, 0)),
    }
    sp, ul, ur, ll, lr = poses.get(pose, poses["rest"])
    _kf_bone(arm, "spine_02", frame, sp)
    _kf_bone(arm, "upperarm_l", frame, ul)
    _kf_bone(arm, "upperarm_r", frame, ur)
    _kf_bone(arm, "lowerarm_l", frame, ll)
    _kf_bone(arm, "lowerarm_r", frame, lr)
