"""10-Second (300-frame @ 30fps) Photoreal PBR 3D Backyard-to-Pool Cutaway Showcase in Blender 5.3.1.
Zero mannequins, zero 2D cutouts — 100% cohesive PBR architecture, Poly Haven HDRI sky, animated rippled water,
glowing underwater LEDs, smooth Bezier construction choreography, and cinematic DoF camera orbit.
"""
import glob
import math
import os
import sys
import bpy

FPS = 30
TOTAL_FRAMES = 300
PBR_DIR = os.path.abspath("tmp/pbr_assets")


def _try(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception:
        return None


def hex_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    return ((int(h[0:2], 16) / 255.0) ** 2.2, (int(h[2:4], 16) / 255.0) ** 2.2, (int(h[4:6], 16) / 255.0) ** 2.2, alpha)


def find_tex(prefix, chan):
    matches = glob.glob(os.path.join(PBR_DIR, f"{prefix}_{chan}.*"))
    return matches[0] if matches else None


def make_pbr_mat(name, prefix=None, fallback_hex="#888888", scale=1.5, roughness=0.55, metallic=0.0, tint=None, coat=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if coat > 0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat

    diff_p = find_tex(prefix, "diff") if prefix else None
    nor_p = find_tex(prefix, "nor") if prefix else None
    rough_p = find_tex(prefix, "rough") if prefix else None

    if diff_p or nor_p or rough_p:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

        if diff_p:
            t_d = nt.nodes.new("ShaderNodeTexImage")
            t_d.image = bpy.data.images.load(diff_p, check_existing=True)
            t_d.projection = "BOX"
            t_d.projection_blend = 0.25
            nt.links.new(mp.outputs["Vector"], t_d.inputs["Vector"])
            if tint:
                mx = nt.nodes.new("ShaderNodeMix")
                mx.data_type = "RGBA"
                mx.blend_type = "MULTIPLY"
                mx.inputs[0].default_value = 0.35
                mx.inputs[7].default_value = hex_rgba(tint)
                nt.links.new(t_d.outputs["Color"], mx.inputs[6])
                nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
            else:
                nt.links.new(t_d.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = hex_rgba(fallback_hex)

        if rough_p:
            t_r = nt.nodes.new("ShaderNodeTexImage")
            t_r.image = bpy.data.images.load(rough_p, check_existing=True)
            t_r.image.colorspace_settings.name = "Non-Color"
            t_r.projection = "BOX"
            t_r.projection_blend = 0.25
            nt.links.new(mp.outputs["Vector"], t_r.inputs["Vector"])
            nt.links.new(t_r.outputs["Color"], bsdf.inputs["Roughness"])

        if nor_p:
            t_n = nt.nodes.new("ShaderNodeTexImage")
            t_n.image = bpy.data.images.load(nor_p, check_existing=True)
            t_n.image.colorspace_settings.name = "Non-Color"
            t_n.projection = "BOX"
            t_n.projection_blend = 0.25
            nt.links.new(mp.outputs["Vector"], t_n.inputs["Vector"])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 0.75
            nt.links.new(t_n.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = hex_rgba(fallback_hex)
    return mat


def make_water_mat():
    mat = bpy.data.materials.new("Mat_Water")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba("#22D3EE")
    bsdf.inputs["Roughness"].default_value = 0.04
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.88
    bsdf.inputs["IOR"].default_value = 1.333
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0

    # Animated 3D wave ripples via Noise Texture -> Bump
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.45
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Animate water ripple drift smoothly across 300 frames
    mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mp.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp.inputs["Location"].default_value = (1.6, 0.9, 0.6)
    mp.inputs["Location"].keyframe_insert("default_value", frame=TOTAL_FRAMES)
    return mat


def make_glass_mat():
    mat = bpy.data.materials.new("Mat_Glass")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba("#E0F2FE")
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Alpha"].default_value = 0.32
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.85
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
    return mat


def make_led_mat():
    mat = bpy.data.materials.new("Mat_LED")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba("#38BDF8")
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_rgba("#7DD3FC")
        bsdf.inputs["Emission Strength"].default_value = 0.0
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=1)
        bsdf.inputs["Emission Strength"].default_value = 0.0
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=215)
        bsdf.inputs["Emission Strength"].default_value = 14.0
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=255)
    return mat


def box(name, size, loc, mat, bevel=0.025):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        m = o.modifiers.new("Bevel", "BEVEL")
        m.width = bevel
        m.segments = 3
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


def setup_scene(samples=24):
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

    # Real Poly Haven HDRI Sky World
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
        bg.inputs["Strength"].keyframe_insert("default_value", frame=215)
        bg.inputs["Strength"].default_value = 0.42
        bg.inputs["Strength"].keyframe_insert("default_value", frame=270)

    # Sun light warming smoothly into golden hour at frame 220-280
    sd = bpy.data.lights.new("Sun", type="SUN")
    sd.energy = 3.8
    sd.angle = math.radians(2.2)
    sd.color = (1.0, 0.96, 0.88)
    so = bpy.data.objects.new("Sun", sd)
    scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(48), math.radians(12), math.radians(36))
    so.keyframe_insert("rotation_euler", frame=1)
    so.rotation_euler = (math.radians(74), math.radians(18), math.radians(52))
    so.keyframe_insert("rotation_euler", frame=285)
    sd.color = (1.0, 0.96, 0.88); sd.keyframe_insert("color", frame=210)
    sd.color = (1.0, 0.62, 0.34); sd.keyframe_insert("color", frame=280)

    # Camera with smooth LookAt + Shallow DoF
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
    tr.target = tgt
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"
    return scene, cam, tgt


def build_showcase():
    scene, cam, tgt = setup_scene(samples=24)

    m_grass = make_pbr_mat("Grass", "grass", "#2E7D32", scale=0.65, roughness=0.80, tint="#4ADE80")
    m_soil = make_pbr_mat("Soil", "soil", "#5B3E29", scale=0.55, roughness=0.92)
    m_clay = make_pbr_mat("Clay", "soil", "#3B281B", scale=0.45, roughness=0.95, tint="#593A28")
    m_conc = make_pbr_mat("Concrete", "concrete", "#94A3B8", scale=0.6, roughness=0.52)
    m_wood = make_pbr_mat("WoodDeck", "wood", "#9A6B42", scale=0.75, roughness=0.45, tint="#E6A972")
    m_tile = make_pbr_mat("PoolTile", "tile", "#0E7490", scale=1.4, roughness=0.16, tint="#38BDF8", coat=0.75)
    m_coping = make_pbr_mat("WhiteCoping", "concrete", "#F1F5F9", scale=0.8, roughness=0.35, tint="#FFFFFF")
    m_cushion = make_pbr_mat("LoungerWhite", None, "#F8FAFC", roughness=0.65)
    m_steel = make_pbr_mat("RebarSteel", None, "#64748B", roughness=0.28, metallic=0.9)
    m_water = make_water_mat()
    m_glass = make_glass_mat()
    m_led = make_led_mat()

    # Outer Earth Cutaway Diorama Island (4 surround blocks around central 3.2 x 2.2m pool pit)
    # Bedrock base underneath
    box("BedrockBase", (6.4, 5.2, 0.7), (0, 0, -2.05), m_clay, 0.03)
    # 4 Soil walls framing the central 3.4 x 2.4 pit (front wall lowered slightly for cutaway visibility!)
    box("SoilBack",  (6.4, 1.4, 1.7), (0,  1.9, -0.85), m_soil, 0.02)
    box("SoilLeft",  (1.5, 2.4, 1.7), (-2.45, 0, -0.85), m_soil, 0.02)
    box("SoilRight", (1.5, 2.4, 1.7), ( 2.45, 0, -0.85), m_soil, 0.02)
    box("SoilFront", (6.4, 1.4, 0.45), (0, -1.9, -1.475), m_soil, 0.02)  # Cutaway front step!

    # Lush Grass Lawn slabs on top of surrounding earth
    box("GrassBack",  (6.44, 1.44, 0.14), (0,  1.9, 0.05), m_grass, 0.03)
    box("GrassLeft",  (1.54, 2.44, 0.14), (-2.45, 0, 0.05), m_grass, 0.03)
    box("GrassRight", (1.54, 2.44, 0.14), ( 2.45, 0, 0.05), m_grass, 0.03)

    # Excavated center dirt plug that lifts out & vanishes in Beat 1 (frames 12-65)
    dirt_plug = box("ExcavateDirt", (3.36, 2.36, 1.65), (0, 0, -0.82), m_soil, 0.02)
    dirt_grass = box("ExcavateGrass", (3.38, 2.38, 0.14), (0, 0, 0.05), m_grass, 0.03)
    dirt_grass.parent = dirt_plug
    dirt_grass.location = (0, 0, 0.87)
    anim_slide(dirt_plug, 14, 64, (0, 0, -0.82), (0, 0, 4.8), hide_before=False)
    dirt_plug.hide_render = True; dirt_plug.keyframe_insert("hide_render", frame=66)
    dirt_grass.hide_render = True; dirt_grass.keyframe_insert("hide_render", frame=66)

    # Beat 2 (frames 68-145): Reinforced Concrete Shell + Steel Rebar Grid
    conc_floor = box("ConcFloor", (3.34, 2.34, 0.22), (0, 0, -1.55), m_conc, 0.02)
    anim_slide(conc_floor, 68, 92, (0, 0, 2.6), (0, 0, -1.55))

    # Rebar grid bars
    for i, rx in enumerate((-1.2, -0.6, 0.0, 0.6, 1.2)):
        bar = box(f"RebarX_{i}", (0.035, 2.2, 0.035), (rx, 0, -1.40), m_steel, 0.005)
        anim_slide(bar, 82 + i * 2, 104 + i * 2, (rx, 0, 2.2), (rx, 0, -1.40))

    # 3 Concrete retaining walls (front stays open cutaway so viewer sees inside!)
    cw_b = box("ConcWallBack",  (3.34, 0.20, 1.56), (0,  1.07, -0.78), m_conc, 0.02)
    cw_l = box("ConcWallLeft",  (0.20, 2.34, 1.56), (-1.57, 0, -0.78), m_conc, 0.02)
    cw_r = box("ConcWallRight", (0.20, 2.34, 1.56), ( 1.57, 0, -0.78), m_conc, 0.02)
    anim_slide(cw_b, 96, 126, (0, 1.07, 2.8), (0, 1.07, -0.78))
    anim_slide(cw_l, 104, 134, (-1.57, 0, 2.8), (-1.57, 0, -0.78))
    anim_slide(cw_r, 112, 142, ( 1.57, 0, 2.8), ( 1.57, 0, -0.78))

    # Beat 3 (frames 145-225): Blue Mosaic Tiles, Cedar Deck, Glass Fence, Rippling Water Fill
    tile_fl = box("TileFloor", (2.94, 2.04, 0.05), (0, -0.05, -1.41), m_tile, 0.01)
    tile_bk = box("TileBack",  (2.94, 0.05, 1.48), (0,  0.94, -0.72), m_tile, 0.01)
    tile_lf = box("TileLeft",  (0.05, 2.04, 1.48), (-1.44, -0.05, -0.72), m_tile, 0.01)
    tile_rt = box("TileRight", (0.05, 2.04, 1.48), ( 1.44, -0.05, -0.72), m_tile, 0.01)
    for idx, t in enumerate((tile_fl, tile_bk, tile_lf, tile_rt)):
        anim_slide(t, 144 + idx * 5, 166 + idx * 5, (t.location.x, t.location.y, 1.8), tuple(t.location))

    # Warm Cedar Wood Poolside Deck + White Coping Trim + 2 Modern Sun Loungers
    deck_b = box("WoodDeckBack", (4.8, 1.20, 0.10), (0, 1.80, 0.14), m_wood, 0.02)
    deck_l = box("WoodDeckLeft", (0.85, 2.4, 0.10), (-2.05, 0.0, 0.14), m_wood, 0.02)
    deck_r = box("WoodDeckRight",(0.85, 2.4, 0.10), ( 2.05, 0.0, 0.14), m_wood, 0.02)
    anim_slide(deck_b, 165, 190, (0, 1.80, 2.4), (0, 1.80, 0.14))
    anim_slide(deck_l, 170, 195, (-2.05, 0, 2.4), (-2.05, 0, 0.14))
    anim_slide(deck_r, 175, 200, ( 2.05, 0, 2.4), ( 2.05, 0, 0.14))

    cope_b = box("CopeBack", (3.50, 0.24, 0.07), (0, 1.12, 0.08), m_coping, 0.015)
    anim_slide(cope_b, 168, 188, (0, 1.12, 2.0), (0, 1.12, 0.08))

    for i, lx in enumerate((-0.85, 0.85)):
        base = box(f"LoungerBase_{i}", (0.68, 1.10, 0.12), (lx, 1.85, 0.25), m_wood, 0.02)
        cush = box(f"LoungerCush_{i}", (0.62, 1.02, 0.08), (lx, 1.85, 0.34), m_cushion, 0.025)
        anim_slide(base, 195 + i * 6, 218 + i * 6, (lx, 1.85, 2.4), (lx, 1.85, 0.25))
        anim_slide(cush, 198 + i * 6, 222 + i * 6, (lx, 1.85, 2.6), (lx, 1.85, 0.34))

    # Front Glass Cutaway Window (holds the sparkling water visually!)
    front_glass = box("CutawayGlass", (2.94, 0.06, 1.44), (0, -1.10, -0.72), m_glass, 0.008)
    anim_slide(front_glass, 180, 202, (0, -1.10, 2.0), (0, -1.10, -0.72))

    # Underwater LED Light Strips (glow dramatically at frame 215-255!)
    led_b = box("LEDBack", (2.80, 0.04, 0.06), (0, 0.90, -0.22), m_led, 0.01)
    led_l = box("LEDLeft", (0.04, 1.90, 0.06), (-1.40, -0.05, -0.22), m_led, 0.01)
    led_r = box("LEDRight",(0.04, 1.90, 0.06), ( 1.40, -0.05, -0.22), m_led, 0.01)
    for l in (led_b, led_l, led_r):
        anim_slide(l, 172, 184, (l.location.x, l.location.y, 1.5), tuple(l.location))

    # Animated Rippling Water Volume rising smoothly from bottom to top (frames 192-250)
    water = box("PoolWater", (2.86, 1.98, 1.32), (0, -0.08, -0.74), m_water, 0.01)
    water.hide_render = True; water.keyframe_insert("hide_render", frame=1)
    water.hide_render = False; water.keyframe_insert("hide_render", frame=192)
    water.scale = (1.0, 1.0, 0.02); water.location = (0, -0.08, -1.36)
    water.keyframe_insert("scale", frame=192); water.keyframe_insert("location", frame=192)
    water.scale = (1.0, 1.0, 1.0); water.location = (0, -0.08, -0.74)
    water.keyframe_insert("scale", frame=248); water.keyframe_insert("location", frame=248)

    # Underwater Point Light illuminating the turquoise water during golden hour
    pld = bpy.data.lights.new("PoolGlow", type="AREA")
    pld.energy = 0.0; pld.size = 2.2; pld.color = (0.18, 0.85, 1.0)
    plo = bpy.data.objects.new("PoolGlow", pld)
    scene.collection.objects.link(plo)
    plo.location = (0, -0.05, -0.95)
    pld.keyframe_insert("energy", frame=210)
    pld.energy = 180.0; pld.keyframe_insert("energy", frame=260)

    # Silky 3-point Cinematic Camera Flight across all 300 frames
    cam_keys = [
        (1,   ( 4.8, -7.8, 4.4), (0.0,  0.0, -0.35)),
        (80,  ( 3.8, -7.2, 3.4), (0.0, -0.1, -0.60)),
        (160, (-3.4, -7.0, 3.0), (0.0, -0.1, -0.55)),
        (235, (-2.2, -6.5, 2.4), (0.0,  0.0, -0.45)),
        (300, ( 2.4, -7.0, 3.1), (0.0,  0.2, -0.35)),
    ]
    for f, cloc, tloc in cam_keys:
        cam.location = cloc; cam.keyframe_insert("location", frame=f)
        tgt.location = tloc; tgt.keyframe_insert("location", frame=f)

    return scene


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    mode = "stills"
    out_dir = "tmp/showcase_10s"
    start_f, end_f = 1, TOTAL_FRAMES
    i = 0
    while i < len(argv):
        if argv[i] == "--final": mode = "final"; i += 1
        elif argv[i] == "--out" and i + 1 < len(argv): out_dir = argv[i + 1]; i += 2
        elif argv[i] == "--start" and i + 1 < len(argv): start_f = int(argv[i + 1]); i += 2
        elif argv[i] == "--end" and i + 1 < len(argv): end_f = int(argv[i + 1]); i += 2
        else: i += 1

    scene = build_showcase()
    fdir = os.path.join(out_dir, "frames")
    os.makedirs(fdir, exist_ok=True)
    if mode == "stills":
        for f in (25, 115, 205, 285):
            scene.frame_set(f)
            scene.render.filepath = os.path.join(fdir, f"still_{f:03d}.png")
            bpy.ops.render.render(write_still=True)
        print("SHOWCASE_STILLS_DONE")
    else:
        scene.frame_start = start_f
        scene.frame_end = end_f
        scene.render.filepath = os.path.join(fdir, "frame_")
        bpy.ops.render.render(animation=True)
        print("SHOWCASE_FRAMES_DONE", start_f, end_f)


if __name__ == "__main__":
    main()
