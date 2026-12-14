"""Full 50-Second (1,500-frame @ 30fps) Photoreal PBR 3D Backyard-to-Luxury-Pool Cutaway Short.
6-beat engineering problem->fix arc modeled on @ujustbuiltit / @MisterMagicYT:
  Beat 1 (f1-195, 0-6.5s):   Hook — backyard hole excavated; muddy water drains/fails in bare dirt.
  Beat 2 (f195-465, 6.5-15.5s): Gravel drainage bed + criss-cross 3D steel rebar cage.
  Beat 3 (f465-750, 15.5-25s):  Reinforced concrete shell + hidden cutaway PVC plumbing & pump.
  Beat 4 (f750-1050, 25-35s):   Blue mosaic tiles, white coping, cedar deck, glass cutaway, sun loungers.
  Beat 5 (f1050-1305, 35-43.5s): Crystal water fills basin + glowing flow pulses through hidden pipes.
  Beat 6 (f1305-1500, 43.5-50s): Golden-hour sunset transition + underwater LEDs ignite hero reveal.
"""
import math
import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from pool_materials import PBR_DIR, _try, build_material_palette

FPS = 30
TOTAL_FRAMES = 1500


def box(name, size, loc, mat, bevel=0.025, rot_deg=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if bevel > 0:
        m = o.modifiers.new("Bevel", "BEVEL")
        m.width = bevel
        m.segments = 3
    _try(bpy.ops.object.shade_smooth)
    o.data.materials.append(mat)
    return o


def cyl(name, radius, depth, loc, mat, rot_deg=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=radius, depth=depth, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    _try(bpy.ops.object.shade_smooth)
    o.data.materials.append(mat)
    return o


def anim_slide(obj, f0, f1, start_loc, end_loc, hide_before=True):
    if hide_before:
        obj.hide_render = True; obj.hide_viewport = True
        obj.keyframe_insert("hide_render", frame=1); obj.keyframe_insert("hide_viewport", frame=1)
        obj.hide_render = False; obj.hide_viewport = False
        obj.keyframe_insert("hide_render", frame=f0); obj.keyframe_insert("hide_viewport", frame=f0)
    obj.location = start_loc
    obj.keyframe_insert("location", frame=f0)
    obj.location = end_loc
    obj.keyframe_insert("location", frame=f1)


def setup_world_and_camera(samples=20):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            pass
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.render.image_settings.file_format = "PNG"

    _try(setattr, scene.eevee, "taa_render_samples", samples)
    _try(setattr, scene.eevee, "use_gtao", True)
    _try(setattr, scene.eevee, "use_raytracing", True)
    _try(setattr, scene.view_settings, "view_transform", "AgX")
    _try(setattr, scene.view_settings, "look", "AgX - Punchy")
    _try(setattr, scene.view_settings, "exposure", 0.05)

    world = bpy.data.worlds.new("SkyWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    sky_exr = os.path.join(PBR_DIR, "sky.exr")
    if os.path.exists(sky_exr):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(sky_exr, check_existing=True)
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.15
        bg.inputs["Strength"].keyframe_insert("default_value", frame=1)
        bg.inputs["Strength"].default_value = 1.15
        bg.inputs["Strength"].keyframe_insert("default_value", frame=1290)
        bg.inputs["Strength"].default_value = 0.38
        bg.inputs["Strength"].keyframe_insert("default_value", frame=1410)

    # Sun light warming smoothly into golden hour at Beat 6 (f1290-1420)
    sd = bpy.data.lights.new("Sun", type="SUN")
    sd.energy = 3.8; sd.angle = math.radians(2.2); sd.color = (1.0, 0.96, 0.88)
    so = bpy.data.objects.new("Sun", sd)
    scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(46), math.radians(10), math.radians(34))
    so.keyframe_insert("rotation_euler", frame=1)
    so.rotation_euler = (math.radians(48), math.radians(12), math.radians(38))
    so.keyframe_insert("rotation_euler", frame=1280)
    so.rotation_euler = (math.radians(76), math.radians(18), math.radians(58))
    so.keyframe_insert("rotation_euler", frame=1440)
    sd.color = (1.0, 0.96, 0.88); sd.keyframe_insert("color", frame=1280)
    sd.color = (1.0, 0.58, 0.30); sd.keyframe_insert("color", frame=1420)

    cd = bpy.data.cameras.new("MainCam")
    cd.lens = 36
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 4.5
    cam = bpy.data.objects.new("MainCam", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    tgt = bpy.data.objects.new("CamTarget", None)
    scene.collection.objects.link(tgt)
    cd.dof.focus_object = tgt
    tr = cam.constraints.new("TRACK_TO")
    tr.target = tgt; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    return scene, cam, tgt


def add_backyard_context(M):
    """Adds wooden backyard privacy fence & stylized 3D corner trees for rich architectural context."""
    # Back privacy fence (posts + horizontal rails + vertical cedar slats)
    for px in (-3.0, -1.5, 0.0, 1.5, 3.0):
        box(f"FencePost_{px}", (0.10, 0.10, 1.45), (px, 2.52, 0.80), M["fence"], 0.01)
    for rz in (0.45, 1.20):
        box(f"FenceRail_{rz}", (6.2, 0.05, 0.08), (0.0, 2.52, rz), M["fence"], 0.008)
    for i in range(28):
        sx = -3.0 + i * (6.0 / 27.0)
        box(f"FenceSlat_{i}", (0.19, 0.03, 1.38), (sx, 2.47, 0.78), M["fence"], 0.006)

    # Stylized 3D corner trees / ornamental shrubs
    for tag, tx, ty in (("TreeL", -2.55, 2.05), ("TreeR", 2.55, 2.05)):
        cyl(f"{tag}_Trunk", 0.08, 0.9, (tx, ty, 0.52), M["trunk"])
        for dz, rad in ((1.10, 0.52), (1.48, 0.40), (1.76, 0.26)):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rad, location=(tx, ty, dz))
            lf = bpy.context.active_object
            lf.name = f"{tag}_Leaf_{dz}"
            _try(bpy.ops.object.shade_smooth)
            lf.data.materials.append(M["foliage"])


def build_full_scene(samples=20):
    scene, cam, tgt = setup_world_and_camera(samples=samples)
    M = build_material_palette(TOTAL_FRAMES)

    # Layered Earth Cutaway Island (Bedrock -> Clay -> Topsoil -> Lush Grass)
    box("BedrockBase", (6.4, 5.2, 0.55), (0, 0, -2.15), M["bedrock"], 0.03)
    box("ClayStrata",  (6.4, 5.2, 0.38), (0, 0, -1.70), M["clay"], 0.02)
    box("SoilBack",  (6.4, 1.4, 1.52), (0,  1.9, -0.76), M["soil"], 0.02)
    box("SoilLeft",  (1.5, 2.4, 1.52), (-2.45, 0, -0.76), M["soil"], 0.02)
    box("SoilRight", (1.5, 2.4, 1.52), ( 2.45, 0, -0.76), M["soil"], 0.02)
    box("SoilFront", (6.4, 1.4, 0.36), (0, -1.9, -1.36), M["soil"], 0.02)

    box("GrassBack",  (6.44, 1.44, 0.14), (0,  1.9, 0.06), M["grass"], 0.03)
    box("GrassLeft",  (1.54, 2.44, 0.14), (-2.45, 0, 0.06), M["grass"], 0.03)
    box("GrassRight", (1.54, 2.44, 0.14), ( 2.45, 0, 0.06), M["grass"], 0.03)
    add_backyard_context(M)

    # --- BEAT 1 (f1-195): Excavate dirt plug + muddy water failure ---
    dirt = box("ExcavateDirt", (3.36, 2.36, 1.52), (0, 0, -0.76), M["soil"], 0.02)
    dgrass = box("ExcavateGrass", (3.38, 2.38, 0.14), (0, 0, 0.06), M["grass"], 0.03)
    dgrass.parent = dirt; dgrass.location = (0, 0, 0.82)
    anim_slide(dirt, 18, 84, (0, 0, -0.76), (0, 0, 5.2), hide_before=False)
    dirt.hide_render = True; dirt.keyframe_insert("hide_render", frame=86)
    dgrass.hide_render = True; dgrass.keyframe_insert("hide_render", frame=86)

    # Muddy failure water rises (f92-135) then drains into soil (f145-188)
    mud = box("MuddyWater", (3.26, 2.26, 0.65), (0, 0, -1.18), M["mud_water"], 0.01)
    mud.hide_render = True; mud.keyframe_insert("hide_render", frame=1)
    mud.hide_render = False; mud.keyframe_insert("hide_render", frame=90)
    mud.scale = (1, 1, 0.04); mud.location = (0, 0, -1.48); mud.keyframe_insert("scale", frame=90); mud.keyframe_insert("location", frame=90)
    mud.scale = (1, 1, 1.0); mud.location = (0, 0, -1.16); mud.keyframe_insert("scale", frame=135); mud.keyframe_insert("location", frame=135)
    mud.scale = (1, 1, 0.03); mud.location = (0, 0, -1.50); mud.keyframe_insert("scale", frame=186); mud.keyframe_insert("location", frame=186)
    mud.hide_render = True; mud.keyframe_insert("hide_render", frame=190)

    # --- BEAT 2 (f195-465): Gravel Drainage Bed + Criss-Cross 3D Steel Rebar Cage ---
    gravel = box("GravelBed", (3.36, 2.36, 0.16), (0, 0, -1.44), M["gravel"], 0.02)
    anim_slide(gravel, 200, 260, (0, 0, 2.8), (0, 0, -1.44))

    for i, rx in enumerate((-1.3, -0.8, -0.3, 0.3, 0.8, 1.3)):
        bar = box(f"RebarX_{i}", (0.035, 2.22, 0.035), (rx, 0, -1.32), M["steel"], 0.005)
        anim_slide(bar, 275 + i * 10, 325 + i * 10, (rx, 0, 2.5), (rx, 0, -1.32))
    for i, ry in enumerate((-0.85, -0.3, 0.3, 0.85)):
        bar = box(f"RebarY_{i}", (3.15, 0.035, 0.035), (0, ry, -1.30), M["steel"], 0.005)
        anim_slide(bar, 345 + i * 12, 395 + i * 12, (0, ry, 2.5), (0, ry, -1.30))

    # --- BEAT 3 (f465-750): Reinforced Concrete Shell + Hidden Underground Plumbing ---
    conc_fl = box("ConcFloor", (3.34, 2.34, 0.22), (0, 0, -1.25), M["concrete"], 0.02)
    anim_slide(conc_fl, 470, 520, (0, 0, 2.8), (0, 0, -1.25))
    cw_b = box("ConcWallBack",  (3.34, 0.20, 1.38), (0,  1.07, -0.62), M["concrete"], 0.02)
    cw_l = box("ConcWallLeft",  (0.20, 2.34, 1.38), (-1.57, 0, -0.62), M["concrete"], 0.02)
    cw_r = box("ConcWallRight", (0.20, 2.34, 1.38), ( 1.57, 0, -0.62), M["concrete"], 0.02)
    anim_slide(cw_b, 525, 575, (0, 1.07, 3.0), (0, 1.07, -0.62))
    anim_slide(cw_l, 550, 600, (-1.57, 0, 3.0), (-1.57, 0, -0.62))
    anim_slide(cw_r, 575, 625, ( 1.57, 0, 3.0), ( 1.57, 0, -0.62))

    # Cutaway underground plumbing (front step reveals bright orange intake + blue return pipes & pump!)
    pipe_in = cyl("PipeIntake", 0.065, 2.4, (-0.5, -1.32, -1.06), M["pipe_orange"], (0, 90, 0))
    pipe_ret = cyl("PipeReturn", 0.065, 2.4, (0.5, -1.48, -1.06), M["pipe_blue"], (0, 90, 0))
    pump = box("FilterPump", (0.52, 0.42, 0.46), (-2.15, -1.40, -0.96), M["pump"], 0.02)
    anim_slide(pipe_in, 630, 680, (-0.5, -3.5, -1.06), (-0.5, -1.32, -1.06))
    anim_slide(pipe_ret, 650, 700, (0.5, -3.5, -1.06), (0.5, -1.48, -1.06))
    anim_slide(pump, 665, 720, (-2.15, -3.6, -0.96), (-2.15, -1.40, -0.96))

    # --- BEAT 4 (f750-1050): Blue Mosaic Tiles, Coping, Cedar Deck, Loungers, Cutaway Glass ---
    for idx, (nm, sz, lc) in enumerate([
        ("TileFloor", (2.94, 2.04, 0.05), (0, -0.05, -1.12)),
        ("TileBack",  (2.94, 0.05, 1.24), (0,  0.94, -0.54)),
        ("TileLeft",  (0.05, 2.04, 1.24), (-1.44, -0.05, -0.54)),
        ("TileRight", (0.05, 2.04, 1.24), ( 1.44, -0.05, -0.54)),
    ]):
        t = box(nm, sz, lc, M["tile"], 0.01)
        anim_slide(t, 755 + idx * 14, 805 + idx * 14, (lc[0], lc[1], 2.2), lc)

    deck_b = box("WoodDeckBack", (4.8, 1.25, 0.10), (0, 1.78, 0.14), M["wood"], 0.02)
    deck_l = box("WoodDeckLeft", (0.85, 2.4, 0.10), (-2.05, 0.0, 0.14), M["wood"], 0.02)
    deck_r = box("WoodDeckRight",(0.85, 2.4, 0.10), ( 2.05, 0.0, 0.14), M["wood"], 0.02)
    cope_b = box("CopeBack", (3.50, 0.24, 0.07), (0, 1.10, 0.10), M["coping"], 0.015)
    anim_slide(deck_b, 830, 885, (0, 1.78, 2.6), (0, 1.78, 0.14))
    anim_slide(deck_l, 845, 900, (-2.05, 0, 2.6), (-2.05, 0, 0.14))
    anim_slide(deck_r, 860, 915, ( 2.05, 0, 2.6), ( 2.05, 0, 0.14))
    anim_slide(cope_b, 875, 920, (0, 1.10, 2.2), (0, 1.10, 0.10))

    # 2 Modern Reclining Sun Loungers (with angled backrests!)
    for i, lx in enumerate((-0.88, 0.88)):
        base = box(f"LoungerBase_{i}", (0.68, 1.15, 0.12), (lx, 1.82, 0.25), M["wood"], 0.02)
        cush = box(f"LoungerCush_{i}", (0.60, 0.78, 0.08), (lx, 1.66, 0.34), M["cushion"], 0.025)
        back = box(f"LoungerBack_{i}", (0.60, 0.42, 0.08), (lx, 2.16, 0.46), M["cushion"], 0.025, rot_deg=(34, 0, 0))
        anim_slide(base, 920 + i * 16, 970 + i * 16, (lx, 1.82, 2.6), (lx, 1.82, 0.25))
        anim_slide(cush, 930 + i * 16, 980 + i * 16, (lx, 1.66, 2.8), (lx, 1.66, 0.34))
        anim_slide(back, 935 + i * 16, 985 + i * 16, (lx, 2.16, 3.0), (lx, 2.16, 0.46))

    front_glass = box("CutawayGlass", (2.94, 0.06, 1.18), (0, -1.10, -0.56), M["glass"], 0.008)
    anim_slide(front_glass, 975, 1025, (0, -1.10, 2.4), (0, -1.10, -0.56))

    for nm, sz, lc in [
        ("LEDBack",  (2.80, 0.04, 0.06), (0, 0.90, -0.14)),
        ("LEDLeft",  (0.04, 1.90, 0.06), (-1.40, -0.05, -0.14)),
        ("LEDRight", (0.04, 1.90, 0.06), ( 1.40, -0.05, -0.14)),
    ]:
        l = box(nm, sz, lc, M["led"], 0.01)
        anim_slide(l, 960, 1005, (lc[0], lc[1], 1.8), lc)

    # --- BEAT 5 (f1050-1305): Crystal Rippling Water Fill + Glowing Circulation Pulses ---
    water = box("PoolWater", (2.86, 1.98, 1.06), (0, -0.08, -0.56), M["water"], 0.01)
    water.hide_render = True; water.keyframe_insert("hide_render", frame=1)
    water.hide_render = False; water.keyframe_insert("hide_render", frame=1050)
    water.scale = (1, 1, 0.03); water.location = (0, -0.08, -1.07)
    water.keyframe_insert("scale", frame=1050); water.keyframe_insert("location", frame=1050)
    water.scale = (1, 1, 1.0); water.location = (0, -0.08, -0.56)
    water.keyframe_insert("scale", frame=1220); water.keyframe_insert("location", frame=1220)

    # Glowing circulation pulse spheres travelling through cutaway return pipe!
    for p_idx in range(3):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.095, location=(-0.7, -1.48, -1.06))
        orb = bpy.context.active_object
        orb.name = f"FlowPulse_{p_idx}"
        orb.data.materials.append(M["flow_glow"])
        st = 1130 + p_idx * 45
        anim_slide(orb, st, st + 70, (-1.7, -1.48, -1.06), (1.7, -1.48, -1.06))
        orb.hide_render = True; orb.keyframe_insert("hide_render", frame=st + 72)

    # --- BEAT 6 (f1305-1500): Golden-Hour Underwater LED Glow ---
    pld = bpy.data.lights.new("PoolGlow", type="AREA")
    pld.energy = 0.0; pld.size = 2.4; pld.color = (0.16, 0.86, 1.0)
    plo = bpy.data.objects.new("PoolGlow", pld)
    scene.collection.objects.link(plo)
    plo.location = (0, -0.05, -0.72)
    pld.keyframe_insert("energy", frame=1290)
    pld.energy = 240.0; pld.keyframe_insert("energy", frame=1380)

    # Dynamic 50-second Cinematic Camera Choreography (wide -> close cutaway -> plumbing -> golden orbit)
    cam_keys = [
        (1,    ( 5.0, -8.0, 4.5), (0.0,  0.2, -0.20)),
        (195,  ( 4.2, -7.2, 3.6), (0.0, -0.1, -0.65)),
        (465,  (-3.8, -6.8, 3.3), (0.0, -0.1, -0.65)),
        (650,  (-2.6, -5.6, 1.8), (-0.4,-0.9, -0.85)),  # Close on underground cutaway plumbing!
        (760,  ( 3.2, -6.6, 3.0), (0.0,  0.0, -0.45)),
        (1050, (-2.8, -6.4, 2.8), (0.0,  0.1, -0.35)),
        (1260, ( 0.4, -5.8, 1.9), (0.0, -0.2, -0.55)),  # Close on rising turquoise water + flow!
        (1500, ( 3.4, -7.4, 3.6), (0.0,  0.2, -0.20)),  # Sweeping golden-hour hero reveal!
    ]
    for f, cloc, tloc in cam_keys:
        cam.location = cloc; cam.keyframe_insert("location", frame=f)
        tgt.location = tloc; tgt.keyframe_insert("location", frame=f)
    return scene


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    mode, out_dir, start_f, end_f = "stills", "tmp/pool_full_50s", 1, TOTAL_FRAMES
    i = 0
    while i < len(argv):
        if argv[i] == "--final": mode = "final"; i += 1
        elif argv[i] == "--out" and i + 1 < len(argv): out_dir = argv[i + 1]; i += 2
        elif argv[i] == "--start" and i + 1 < len(argv): start_f = int(argv[i + 1]); i += 2
        elif argv[i] == "--end" and i + 1 < len(argv): end_f = int(argv[i + 1]); i += 2
        else: i += 1

    scene = build_full_scene(samples=20)
    fdir = os.path.join(out_dir, "frames")
    os.makedirs(fdir, exist_ok=True)
    if mode == "stills":
        for f in (120, 360, 690, 960, 1185, 1460):
            scene.frame_set(f)
            scene.render.filepath = os.path.join(fdir, f"still_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        print("FULL50S_STILLS_DONE")
    else:
        scene.frame_start = start_f
        scene.frame_end = end_f
        scene.render.filepath = os.path.join(fdir, "frame_")
        bpy.ops.render.render(animation=True)
        print("FULL50S_FRAMES_DONE", start_f, end_f)


if __name__ == "__main__":
    main()
