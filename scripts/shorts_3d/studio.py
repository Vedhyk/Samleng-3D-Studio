"""Blender 4.2-5.x EEVEE studio environment, lighting, PBR materials, and keyframe helpers."""
import math
import bpy


def _try(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception:
        return None


def hex_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    # sRGB -> Linear approximation for accurate Blender EEVEE colors
    return (r ** 2.2, g ** 2.2, b ** 2.2, alpha)


def make_mat(name, color_hex, roughness=0.38, metallic=0.0, emission=0.0, coat=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        rgba = hex_rgba(color_hex)
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if coat > 0 and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
        if emission > 0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = rgba
            bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def set_interp(obj, data_path, frame, interp="BEZIER"):
    if not obj or not obj.animation_data or not obj.animation_data.action:
        return
    act = obj.animation_data.action
    fcurves = getattr(act, "fcurves", None)
    if not fcurves:
        return
    for fc in fcurves:
        if data_path in fc.data_path:
            for kp in fc.keyframe_points:
                if abs(kp.co.x - frame) < 0.5:
                    kp.interpolation = interp


def kf_loc_rot(obj, frame, loc=None, rot_deg=None, scale=None, interp="BEZIER"):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert(data_path="location", frame=frame)
        set_interp(obj, "location", frame, interp)
    if rot_deg is not None:
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)
        set_interp(obj, "rotation_euler", frame, interp)
    if scale is not None:
        obj.scale = scale if isinstance(scale, tuple) else (scale, scale, scale)
        obj.keyframe_insert(data_path="scale", frame=frame)
        set_interp(obj, "scale", frame, interp)


def kf_hide(obj, frame, hidden):
    obj.hide_render = hidden
    obj.hide_viewport = hidden
    obj.keyframe_insert(data_path="hide_render", frame=frame)
    obj.keyframe_insert(data_path="hide_viewport", frame=frame)


def setup_zackd_studio(total_frames=1440, fps=30, samples=16, fast_preview=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # Support both Blender 4.2-4.x (BLENDER_EEVEE_NEXT) and 5.x (BLENDER_EEVEE)
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            pass

    scene.render.resolution_x = 540 if fast_preview else 1080
    scene.render.resolution_y = 960 if fast_preview else 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 15

    _try(setattr, scene.eevee, "taa_render_samples", 8 if fast_preview else samples)
    _try(setattr, scene.eevee, "use_gtao", True)
    _try(setattr, scene.eevee, "use_raytracing", False)  # Fast crisp softbox GI look
    _try(setattr, scene.view_settings, "view_transform", "AgX")
    _try(setattr, scene.view_settings, "look", "AgX - Punchy")
    _try(setattr, scene.view_settings, "exposure", 0.15)

    # World background (animated between cyan-teal studio void and dark blue-grey reveal)
    world = bpy.data.worlds.new("ZackDWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = hex_rgba("#24C2CC")
        bg.inputs[1].default_value = 1.05

    # Curved studio cyclorama backdrop sphere for smooth radial teal gradient
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=24.0, location=(0, 0, 2.0))
    cyclo = bpy.context.active_object
    cyclo.name = "Cyclorama"
    _try(bpy.ops.object.shade_smooth)
    cmat = make_mat("Mat_Cyclo", "#27C6D0", roughness=0.95, emission=0.65)
    cyclo.data.materials.append(cmat)

    # 3-Point Softbox Area Lighting
    lights = {}
    for name, loc, rot, energy, size, col in [
        ("KeyLight", (3.6, -4.2, 5.2), (52, 0, 38), 320, 4.5, "#FFFDF8"),
        ("FillLight", (-4.8, -3.0, 3.0), (65, 0, -52), 140, 5.5, "#E0F7FA"),
        ("RimLight", (0.5, 4.5, 4.8), (-48, 0, 175), 220, 4.0, "#B2EBF2"),
    ]:
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = hex_rgba(col)[:3]
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot)
        lights[name] = lo

    # Main Camera + LookAt target empty for silky smooth camera cuts & tracking
    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.lens = 52
    cam_data.clip_start = 0.05
    cam_obj = bpy.data.objects.new("MainCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    target = bpy.data.objects.new("CamTarget", None)
    scene.collection.objects.link(target)
    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    return scene, cam_obj, target, lights, cmat, bg


def animate_lighting_mood(frame, cmat, bg, lights, dark=False):
    bsdf = cmat.node_tree.nodes.get("Principled BSDF")
    col = hex_rgba("#16212E" if dark else "#27C6D0")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Base Color"].keyframe_insert("default_value", frame=frame)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = col
            bsdf.inputs["Emission Color"].keyframe_insert("default_value", frame=frame)
            bsdf.inputs["Emission Strength"].default_value = 0.35 if dark else 0.65
            bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=frame)
    if bg:
        bg.inputs[0].default_value = hex_rgba("#131C27" if dark else "#24C2CC")
        bg.inputs[0].keyframe_insert("default_value", frame=frame)
    if "KeyLight" in lights:
        lights["KeyLight"].data.energy = 210 if dark else 340
        lights["KeyLight"].data.keyframe_insert("energy", frame=frame)
    if "FillLight" in lights:
        lights["FillLight"].data.energy = 95 if dark else 150
        lights["FillLight"].data.keyframe_insert("energy", frame=frame)
    if "RimLight" in lights:
        lights["RimLight"].data.energy = 360 if dark else 220
        lights["RimLight"].data.keyframe_insert("energy", frame=frame)
