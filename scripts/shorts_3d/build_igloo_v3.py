"""48-second (1440-frame) Arctic Igloo V3: brand-new snowy pine biome, 4 visual failures -> fixes,
4-camera hard cuts + collapse shake, Motion Blur, animated cartoon guy & Pug, and warm twilight reveal."""
import math
import random
import sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_world import box, cyl, keys, move, show, grow, mesh
from char_presets import import_gltf_prop, spawn_character
from pool_full_50s import setup_world_and_camera
from pool_materials import make_pbr_mat, hex_rgba


def make_arctic_mats():
    M = {}
    M['snow'] = make_pbr_mat('snow', None, '#EEF6FF', roughness=0.58)
    M['snow_block'] = make_pbr_mat('snow_block', None, '#DCEBF7', roughness=0.50)
    M['ice_glaze'] = make_pbr_mat('ice_glaze', None, '#A8E6FF', roughness=0.08, metallic=0.05)
    M['frozen_ground'] = make_pbr_mat('frozen_ground', None, '#4E6278', roughness=0.75)
    M['pine'] = make_pbr_mat('pine', None, '#1D4D3E', roughness=0.82)
    M['bark'] = make_pbr_mat('bark', None, '#4A3728', roughness=0.88)
    M['cold_blue'] = make_pbr_mat('cold_blue', None, '#33C8FF', emission=3.2, roughness=0.2)
    M['warm_amber'] = make_pbr_mat('warm_amber', None, '#FF9E2C', emission=4.0, roughness=0.2)
    M['rug'] = make_pbr_mat('rug', None, '#A8422D', roughness=0.90)

    # Crystal-clear cutaway glass
    glass = bpy.data.materials.new('igloo_glass')
    glass.use_nodes = True
    gnt = glass.node_tree
    gnt.nodes.clear()
    g_out, g_mix = gnt.nodes.new('ShaderNodeOutputMaterial'), gnt.nodes.new('ShaderNodeMixShader')
    g_mix.inputs['Fac'].default_value = 0.06
    g_tr, g_gl = gnt.nodes.new('ShaderNodeBsdfTransparent'), gnt.nodes.new('ShaderNodeBsdfGlossy')
    g_tr.inputs['Color'].default_value = hex_rgba('#F4FCFF')
    g_gl.inputs['Color'].default_value = hex_rgba('#D8F4FF')
    g_gl.inputs['Roughness'].default_value = 0.03
    gnt.links.new(g_tr.outputs[0], g_mix.inputs[1])
    gnt.links.new(g_gl.outputs[0], g_mix.inputs[2])
    gnt.links.new(g_mix.outputs[0], g_out.inputs[0])
    M['glass'] = glass

    # 4D Volumetric CO2 Mist (f810..960)
    fog = bpy.data.materials.new('co2_mist')
    fog.use_nodes = True
    nt = fog.node_tree
    nt.nodes.clear()
    out, vol = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = hex_rgba('#55E645')
    vol.inputs['Emission Color'].default_value = hex_rgba('#39CC2E')
    vol.inputs['Emission Strength'].default_value = 0.20
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.noise_dimensions = '4D'
    noise.inputs['Scale'].default_value = 2.8
    keys(noise.inputs['W'], 'default_value', (805, 0.0), (965, 3.6))
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.35, (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.78, (1, 1, 1, 1)
    mult = nt.nodes.new('ShaderNodeMath')
    mult.operation = 'MULTIPLY'
    keys(mult.inputs[1], 'default_value', (1, 0.0), (805, 0.0), (840, 1.35), (905, 1.35), (965, 0.0))
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], mult.inputs[0])
    nt.links.new(mult.outputs['Value'], vol.inputs['Density'])
    nt.links.new(vol.outputs['Volume'], out.inputs['Volume'])
    M['co2_mist'] = fog
    return M


def build_arctic_environment(M, scene):
    """Snowy Arctic landscape + snow-dusted pine forest + falling blizzard snow particles."""
    box('SnowTerrain', (32, 26, 0.4), (0, 6.5, -0.2), M['snow'])
    box('IceStratum', (8.6, 4.0, 2.2), (0, 0.35, -1.25), M['frozen_ground'])
    # Snow-capped evergreen pine trees framing the background
    rng = random.Random(303)
    for x, y, h in [(-3.6, 2.6, 3.4), (-2.5, 4.2, 4.1), (3.4, 2.8, 3.6), (2.7, 4.6, 4.3),
                    (-5.0, 5.5, 4.6), (4.8, 5.2, 4.4), (-0.8, 6.2, 4.0), (1.3, 6.6, 4.2)]:
        cyl('Trunk', 0.11, h * 0.45, (x, y, h * 0.22), M['bark'])
        for tier in range(3):
            z = h * (0.36 + tier * 0.24)
            r = (1.05 - tier * 0.26) * (h / 3.8)
            bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=r, depth=h * 0.34, location=(x, y, z))
            cone = bpy.context.object
            cone.data.materials.append(M['pine'])
            bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=r * 0.78, depth=h * 0.16, location=(x, y, z + h * 0.11))
            cap = bpy.context.object
            cap.data.materials.append(M['snow'])
    # Animated falling snow flakes (2 batches drifting down)
    for b_idx in range(2):
        vs, fs = [], []
        for _ in range(90):
            x, y, z = rng.uniform(-3.8, 3.8), rng.uniform(-2.2, 3.6), rng.uniform(0.2, 5.4)
            k = len(vs)
            vs.extend([(x, y, z), (x + 0.045, y, z), (x + 0.02, y, z + 0.045)])
            fs.append((k, k + 1, k + 2))
        flakes = mesh(f'Snowfall_{b_idx}', vs, fs, [M['snow']])
        keys(flakes, 'location', (1, (0, 0, b_idx * 2.5)), (720, (-0.9, 0, -2.5 + b_idx * 2.5)), (1440, (-1.8, 0, -5.0 + b_idx * 2.5)))


def build_spiral_igloo_dome(M, start_f=345):
    """Build a cutaway hemispherical igloo from interlocking curved snow blocks (back 210 deg)."""
    radius = 1.62
    rings = [
        (0.18, 12, 1.58, 0.34),
        (0.54, 11, 1.48, 0.34),
        (0.88, 10, 1.30, 0.33),
        (1.18, 8,  1.04, 0.31),
        (1.42, 6,  0.70, 0.29),
    ]
    idx = 0
    for r_i, (z, count, rad, h) in enumerate(rings):
        for j in range(count):
            ang = math.radians(-18 + (216.0 * j / max(1, count - 1)))
            x, y = rad * math.cos(ang), rad * math.sin(ang)
            arc_w = (rad * math.radians(216.0 / count)) * 0.96
            blk = box(f'IglooBlock_{r_i}_{j}', (arc_w, 0.26, h), (x, y, z), M['snow_block'], 0.015)
            blk.rotation_euler = (0, 0, ang + math.pi * 0.5)
            f0 = start_f + idx * 3
            move(blk, f0, f0 + 18, (0, 0, 2.2))
            idx += 1
    # Top keystone ring leaving a small vent hole at peak (f915 reveals vent!)
    for j in range(4):
        ang = math.radians(45 + j * 90)
        blk = box(f'Keystone_{j}', (0.42, 0.26, 0.22), (0.28 * math.cos(ang), 0.28 * math.sin(ang), 1.60), M['snow_block'], 0.015)
        blk.rotation_euler = (0, 0, ang)
        move(blk, start_f + idx * 3, start_f + idx * 3 + 18, (0, 0, 2.0))
        idx += 1
    # Ice glaze inner lining appears during Beat 4 (f1010..1080)
    glaze = cyl('IceGlaze', 1.42, 0.05, (0, 0.25, 0.03), M['ice_glaze'])
    grow(glaze, 1005, 1060, 2)


def setup_director_cameras(scene):
    def make_cam(name, lens, fstop, loc_keys, tgt_keys):
        tgt = bpy.data.objects.new(name + '_Tgt', None)
        scene.collection.objects.link(tgt)
        cdata = bpy.data.cameras.new(name)
        cdata.lens, cdata.dof.use_dof, cdata.dof.focus_object, cdata.dof.aperture_fstop = lens, True, tgt, fstop
        cam = bpy.data.objects.new(name, cdata)
        scene.collection.objects.link(cam)
        tr = cam.constraints.new('TRACK_TO')
        tr.target, tr.track_axis, tr.up_axis = tgt, 'TRACK_NEGATIVE_Z', 'UP_Y'
        keys(cam, 'location', *loc_keys)
        keys(tgt, 'location', *tgt_keys)
        return cam

    c_wide = make_cam('CamWide', 35, 6.3, [(1, (2.4, -6.6, 2.6)), (720, (-2.2, -6.5, 2.8)), (1440, (2.2, -6.7, 2.5))],
                      [(1, (0, 0.1, 0.75)), (720, (0, 0.1, 0.65)), (1440, (0, 0.1, 0.70))])
    tight_locs = [(1, (0.4, -4.0, 1.2)), (228, (0.3, -3.8, 1.35))]
    for i in range(1, 14):
        f, amp = 228 + i * 2, 0.13 * math.exp(-i * 0.22)
        tight_locs.append((f, (0.3 + amp * math.sin(i * 2.7), -3.8, 1.35 + amp * math.cos(i * 3.1))))
    tight_locs.extend([(660, (-0.3, -3.9, 0.35)), (850, (0.2, -3.7, 0.95)), (1120, (0.15, -3.5, 0.85))])
    c_tight = make_cam('CamTight', 42, 4.5, tight_locs,
                       [(1, (0, 0.1, 0.9)), (240, (0, 0.1, 0.95)), (660, (0, 0.0, -0.25)), (850, (0, 0.1, 0.85)), (1120, (0, 0.2, 0.65))])
    c_top = make_cam('CamTop', 34, 6.3, [(1, (-0.5, -3.6, 5.4)), (700, (0.6, -3.5, 5.2))], [(1, (0, 0.1, 0.5)), (700, (0, 0.1, 0.5))])
    c_hero = make_cam('CamHero', 38, 4.0, [(1200, (1.8, -5.0, 1.45)), (1440, (-1.2, -4.3, 1.15))], [(1200, (0, 0.15, 0.65)), (1440, (0, 0.15, 0.65))])
    cuts = [(1, c_wide), (120, c_tight), (220, c_tight), (335, c_top), (470, c_wide), (585, c_tight),
            (695, c_wide), (805, c_tight), (925, c_wide), (1040, c_tight), (1200, c_hero)]
    scene.timeline_markers.clear()
    for frame, cam in cuts:
        scene.timeline_markers.new(f'Cut_{frame}', frame=frame).camera = cam
    scene.camera = c_wide


def build_igloo_scene(scene):
    M = make_arctic_mats()
    build_arctic_environment(M, scene)

    # FAILURE #1 (f1..335): Flat-roofed square snow house COLLAPSES under heavy snow load!
    for obj in (box('FlatWallL', (0.24, 2.2, 1.45), (-1.2, 0.1, 0.72), M['snow_block']),
                box('FlatWallR', (0.24, 2.2, 1.45), (1.2, 0.1, 0.72), M['snow_block']),
                box('FlatWallB', (2.6, 0.24, 1.45), (0.0, 1.1, 0.72), M['snow_block'])):
        show(obj, 1, 340)
    rng = random.Random(19)
    for ix in range(4):
        cx = -0.92 + ix * 0.61
        slab = box(f'FlatRoof_{ix}', (0.59, 2.15, 0.16), (cx, 0.1, 1.52), M['snow_block'], 0.01)
        show(slab, 1, 340)
        d = abs(ix - 1.5) * 4
        keys(slab, 'location', (1, (cx, 0.1, 1.52)), (225 + d, (cx, 0.1, 1.52)), (268 + d, (cx * 0.82, 0.1, 0.24)))
        keys(slab, 'rotation_euler', (225 + d, (0, 0, 0)), (268 + d, (rng.uniform(-0.4, 0.4), (0.6 if ix < 2 else -0.6), 0)))
    snow_pile = box('HeavySnow', (2.65, 2.2, 0.45), (0, 0.1, 1.82), M['snow'])
    move(snow_pile, 165, 224, (0, 0, 2.5))
    show(snow_pile, 165, 340)
    keys(snow_pile, 'location', (224, (0, 0.1, 1.82)), (270, (0, 0.1, 0.78)))

    # FIX #1 (f345..575): Spiral interlocking snow dome!
    build_spiral_igloo_dome(M, 345)

    # FAILURE #2 (f580..690) -> FIX #2 (f690..800): Cold blue wind rushes in -> Sunken cold-trap pit + raised sleeping platform!
    for n in range(6):
        st = 585 + n * 16
        orb = cyl(f'ColdWind_{n}', 0.075, 0.55, (-1.8, -0.35, 0.25 + (n % 2) * 0.18), M['cold_blue'], (0, 90, 0))
        show(orb, st, st + 35)
        keys(orb, 'location', (st, (-1.9, -0.35, 0.28)), (st + 34, (0.9, 0.2, 0.28)))
    # Sunken cold-trap step + raised warm snow platform + cozy rug
    grow(box('WarmPlatform', (2.35, 1.25, 0.46), (0.0, 0.55, 0.23), M['snow_block']), 690, 745)
    grow(box('CozyRug', (1.95, 1.05, 0.04), (0.0, 0.52, 0.48), M['rug']), 740, 780, 0)
    # Cold air trapped down low in the sunken trench
    for n in range(4):
        st = 730 + n * 24
        orb = cyl(f'TrappedCold_{n}', 0.06, 0.35, (-1.4, -0.65, -0.18), M['cold_blue'], (0, 90, 0))
        show(orb, st, st + 50)
        keys(orb, 'location', (st, (-1.4, -0.65, -0.15)), (st + 48, (1.2, -0.65, -0.22)))

    # FAILURE #3 (f805..965): Green CO2 mist builds up -> tiny peak vent clears it with rising warm air dots!
    show(box('CO2Dome', (2.3, 1.8, 1.25), (0, 0.25, 0.85), M['co2_mist']), 805, 970)
    for n in range(5):
        st = 905 + n * 22
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.065)
        dot = bpy.context.object
        dot.data.materials.append(M['warm_amber'])
        show(dot, st, st + 45)
        keys(dot, 'location', (st, (0, 0.15, 0.65)), (st + 44, (0, 0.15, 2.35)))

    # FIX #4 + LIVING INTERIOR (f975..1440): Lantern, Clapping Guy, Jumping Pug, Crystal Cutaway Glass!
    import_gltf_prop('Lantern_01', (-0.52, 0.28, 0.50), 0.36, 0, 975, 1015, (0, -2.0, 0))
    spawn_character('male_casual', 'Man_Clapping', (0.12, 0.45, 0.50), 1.02, 8, 990, 1030, (0, -2.0, 0))
    spawn_character('pug', 'Jump', (0.72, 0.25, 0.50), 0.38, -22, 1000, 1038, (0, -2.0, 0))
    move(box('CutawayGlass', (2.95, 0.04, 1.65), (0, -0.58, 0.82), M['glass']), 1060, 1110, (0, 0, 4.0))

    # ARCTIC TWILIGHT + WARM FURNACE GLOW INSIDE IGLOO (f1040..1260)
    def igloo_light(name, xyz, color, energy):
        data = bpy.data.lights.new(name, 'POINT')
        data.color, data.shadow_soft_size, data.specular_factor = color, 0.32, 0
        keys(data, 'energy', (1, 0), (960, 0), (1020, energy * 0.5), (1180, energy))
        obj = bpy.data.objects.new(name, data)
        obj.location = xyz
        scene.collection.objects.link(obj)
    igloo_light('IglooFurnace', (0.0, 0.25, 1.05), (1.0, 0.66, 0.26), 115)
    igloo_light('LanternPoint', (-0.52, 0.28, 0.72), (1.0, 0.55, 0.18), 55)

    sun = next(o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN')
    sun.data.animation_data_clear()
    sun.animation_data_clear()
    keys(sun, 'rotation_euler', (1, (0.62, -0.42, -0.55)), (1120, (0.62, -0.42, -0.55)), (1280, (1.35, -0.35, -0.65)))
    keys(sun.data, 'color', (1, (0.86, 0.93, 1.0)), (1120, (0.86, 0.93, 1.0)), (1280, (0.35, 0.48, 0.85)))
    bg = scene.world.node_tree.nodes.get('Background').inputs['Strength']
    scene.world.node_tree.animation_data_clear()
    keys(bg, 'default_value', (1, 1.05), (1120, 1.05), (1280, 0.32))
    setup_director_cameras(scene)


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    mode = args[1]
    scene, _, _ = setup_world_and_camera(20)
    scene.frame_end = 1440
    scene.render.image_settings.compression = 12
    scene.view_settings.exposure = 0.55
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45
    if '--preview' in args:
        scene.render.resolution_x, scene.render.resolution_y = 540, 960
        scene.eevee.taa_render_samples = 4
    build_igloo_scene(scene)
    a, b = int(mode), int(args[2])
    step = 2 if '--preview' in args else 1
    for frame in range(a, b + 1, step):
        scene.frame_set(frame)
        scene.render.filepath = str(out / f'frame_{frame:04d}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
