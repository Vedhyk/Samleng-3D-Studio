"""48-second (1440-frame) Underground Bunker V2 Level 3: 4-camera hard cuts + impact shake,
fractured collapse, 4D volumetric CO2 mist, 3D labels, Motion Blur, CC0 props & animated cartoon presets."""
import math
import random
import sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_world import box, cyl, keys, move, show, grow, light, world
from char_presets import add_3d_label, import_gltf_prop, spawn_character
from pool_materials import make_pbr_mat, hex_rgba


def make_v2_mats(M):
    M['membrane'] = make_pbr_mat('membrane', None, '#161A20', roughness=0.45)
    M['i_beam'] = make_pbr_mat('i_beam', None, '#4A5564', metallic=0.88, roughness=0.30)
    M['hatch'] = make_pbr_mat('hatch', None, '#2A333E', metallic=0.82, roughness=0.35)
    M['label_gold'] = make_pbr_mat('label_gold', None, '#FFEA00', emission=2.4, roughness=0.25)
    M['label_cyan'] = make_pbr_mat('label_cyan', None, '#2AF5FF', emission=2.2, roughness=0.25)
    M['alarm_red'] = make_pbr_mat('alarm_red', None, '#FF2A1A', emission=0.0, roughness=0.2)
    bs_al = M['alarm_red'].node_tree.nodes.get('Principled BSDF')
    bs_al.inputs['Emission Color'].default_value = hex_rgba('#FF2A1A')
    blink = [(1, 0.0), (745, 0.0)]
    for f in range(750, 910, 16):
        blink.extend([(f, 9.0), (f + 8, 0.4)])
    blink.append((925, 0.0))
    keys(bs_al.inputs['Emission Strength'], 'default_value', *blink)

    glass = bpy.data.materials.new('bunker_glass')
    glass.use_nodes = True
    gnt = glass.node_tree
    gnt.nodes.clear()
    g_out, g_mix = gnt.nodes.new('ShaderNodeOutputMaterial'), gnt.nodes.new('ShaderNodeMixShader')
    g_mix.inputs['Fac'].default_value = 0.07
    g_tr, g_gl = gnt.nodes.new('ShaderNodeBsdfTransparent'), gnt.nodes.new('ShaderNodeBsdfGlossy')
    g_tr.inputs['Color'].default_value = hex_rgba('#F4FCFF')
    g_gl.inputs['Color'].default_value = hex_rgba('#DDF6FF')
    g_gl.inputs['Roughness'].default_value = 0.03
    gnt.links.new(g_tr.outputs[0], g_mix.inputs[1])
    gnt.links.new(g_gl.outputs[0], g_mix.inputs[2])
    gnt.links.new(g_mix.outputs[0], g_out.inputs[0])
    M['bunker_glass'] = glass

    fog = bpy.data.materials.new('co2_volumetric')
    fog.use_nodes = True
    nt = fog.node_tree
    nt.nodes.clear()
    out, vol = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = hex_rgba('#5AE848')
    vol.inputs['Emission Color'].default_value = hex_rgba('#3BD12E')
    vol.inputs['Emission Strength'].default_value = 0.22
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.noise_dimensions = '4D'
    noise.inputs['Scale'].default_value = 2.6
    noise.inputs['Detail'].default_value = 5.0
    keys(noise.inputs['W'], 'default_value', (740, 0.0), (960, 4.2))
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.36, (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.78, (1, 1, 1, 1)
    mult = nt.nodes.new('ShaderNodeMath')
    mult.operation = 'MULTIPLY'
    keys(mult.inputs[1], 'default_value', (1, 0.0), (740, 0.0), (785, 1.4), (885, 1.4), (960, 0.0))
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], mult.inputs[0])
    nt.links.new(mult.outputs['Value'], vol.inputs['Density'])
    nt.links.new(vol.outputs['Volume'], out.inputs['Volume'])
    M['co2_volumetric'] = fog


def build_air_circuit(M):
    intake = [(-1.38, 1.55, 0.42), (-1.38, 1.55, -0.35), (-1.38, 0.75, -0.35), (-1.38, 0.75, -1.16), (-0.52, 0.75, -1.16)]
    exhaust = [(0.52, 0.75, -1.16), (1.38, 0.75, -1.16), (1.38, 0.75, -0.35), (1.38, 1.55, -0.35), (1.38, 1.55, 0.42)]
    for segs, mat_key, f0 in [(intake, 'pipe_orange', 845), (exhaust, 'pipe_blue', 870)]:
        route = [Vector(p) for p in segs]
        for i, (a, b) in enumerate(zip(route, route[1:])):
            p = cyl('AirPipe', 0.055, (b - a).length + 0.02, (a + b) * 0.5, M[mat_key])
            p.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler()
            move(p, f0 + i * 5, f0 + 20 + i * 5, (0, 0, 1.5))
        cap = cyl('SnorkelCap', 0.11, 0.08, (segs[0][0] if mat_key == 'pipe_orange' else segs[-1][0], 1.55, 0.46), M['hatch'])
        move(cap, f0 + 18, f0 + 36, (0, 0, 1.3))
    move(box('AirScrubber', (1.08, 0.28, 0.42), (0.0, 0.72, -1.16), M['pump'], 0.02), 860, 895, (0, -2.0, 0))
    for dx in (-0.28, 0.28):
        move(cyl('FanRing', 0.14, 0.04, (dx, 0.57, -1.16), M['aqua'], (90, 0, 0)), 870, 900, (0, -2.0, 0))
    move(cyl('CO2Alarm', 0.08, 0.05, (0.0, 0.85, -0.45), M['alarm_red'], (90, 0, 0)), 740, 755, (0, -1.6, 0))
    route = [Vector(p) for p in intake]
    lengths = [(b - a).length for a, b in zip(route, route[1:])]
    total_len = sum(lengths)
    for n in range(4):
        start = 905 + n * 42
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.07)
        orb = bpy.context.object
        orb.data.materials.append(M['flow_glow'])
        show(orb, start, start + 80)
        for i in range(80):
            d = total_len * i / 79.0
            for j, L in enumerate(lengths):
                if d <= L or j == len(lengths) - 1:
                    keys(orb, 'location', (start + i, route[j].lerp(route[j + 1], min(1.0, d / max(1e-4, L)))))
                    break
                d -= L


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

    c_wide = make_cam('CamWide', 36, 6.3, [(1, (2.3, -6.8, 3.5)), (720, (-2.1, -6.7, 3.6)), (1440, (2.4, -7.0, 3.7))],
                      [(1, (0, 0, -0.95)), (720, (0, 0, -0.85)), (1440, (0, 0.1, -0.75))])
    tight_locs = [(1, (0.5, -4.1, 0.7)), (436, (0.35, -3.7, 0.25))]
    for i in range(1, 16):
        f, amp = 436 + i * 2, 0.14 * math.exp(-i * 0.22)
        tight_locs.append((f, (0.35 + amp * math.sin(i * 2.5), -3.7, 0.25 + amp * math.cos(i * 3.1))))
    tight_locs.extend([(820, (-0.3, -3.9, 0.35)), (1160, (0.25, -3.6, -0.35))])
    c_tight = make_cam('CamTight', 42, 4.5, tight_locs,
                       [(1, (0, -0.1, -1.0)), (450, (0, -0.1, -0.75)), (820, (0, 0.2, -0.95)), (1160, (0, 0.35, -1.05))])
    c_top = make_cam('CamTop', 34, 6.3, [(1, (-0.5, -3.3, 5.5)), (700, (0.5, -3.1, 5.2))], [(1, (0, 0, -1.0)), (700, (0, 0, -0.8))])
    c_hero = make_cam('CamHero', 38, 4.0, [(1250, (1.6, -5.4, 2.0)), (1440, (-1.1, -4.6, 1.55))], [(1250, (0, 0.1, -0.55)), (1440, (0, 0.2, -0.45))])
    cuts = [(1, c_wide), (115, c_tight), (225, c_top), (340, c_wide), (432, c_tight), (540, c_top),
            (645, c_wide), (748, c_tight), (855, c_wide), (960, c_tight), (1085, c_wide), (1170, c_top), (1255, c_hero)]
    scene.timeline_markers.clear()
    for frame, cam in cuts:
        scene.timeline_markers.new(f'Cut_{frame}', frame=frame).camera = cam
    scene.camera = c_wide


def build_bunker_v2(M, scene):
    make_v2_mats(M)
    for z, h, m in [(-4.45, 3.6, 'soil'), (-2.55, 0.34, 'clay'), (-2.30, 0.16, 'soil')]:
        box('Stratum', (9.2, 4.4, h), (0, 0.35, z), M[m])
    for x, y, w, d in [(0, 2.15, 6.8, 1.9), (-2.6, 0, 1.6, 2.4), (2.6, 0, 1.6, 2.4)]:
        box('Bank', (w, d, 2.24), (x, y, -1.11), M['soil'])
        box('Grass', (w, d, 0.12), (x, y, 0.06), M['grass'])

    # FAILURE #1 (f1..215): Flooded pit + bobbing crate
    for obj in (box('NaiveFloor', (3.3, 2.25, 0.18), (0, -0.02, -2.12), M['concrete']),
                box('NaiveBack', (3.3, 0.16, 1.72), (0, 1.02, -1.22), M['concrete'])):
        show(obj, 1, 220)
    flood = box('FloodWater', (3.18, 2.15, 0.95), (0, -0.02, -1.62), M['mud_water'], 0.02)
    show(flood, 1, 220)
    keys(flood, 'scale', (1, (1, 1, 0.04)), (65, (1, 1, 0.96)), (175, (1, 1, 0.96)), (215, (1, 1, 0.02)))
    keys(flood, 'location', (1, (0, -0.02, -2.02)), (65, (0, -0.02, -1.56)), (175, (0, -0.02, -1.56)), (215, (0, -0.02, -2.02)))
    bob = box('FloatingCrate', (0.36, 0.36, 0.24), (0.35, -0.15, -1.04), M['wood'], 0.02)
    show(bob, 45, 200)
    keys(bob, 'location', (45, (0.35, -0.15, -1.42)), (75, (0.35, -0.15, -1.06)), (120, (0.28, -0.12, -1.02)), (165, (0.38, -0.18, -1.07)), (198, (0.35, -0.15, -1.85)))
    keys(bob, 'rotation_euler', (45, (0.08, -0.06, 0.2)), (120, (-0.12, 0.10, 0.45)), (175, (0.09, -0.08, 0.15)))

    # FIX #1 (f220..360): Gravel + black membrane
    grow(box('GravelBed', (3.55, 2.38, 0.28), (0, 0, -2.08), M['gravel']), 220, 275)
    for i, (x, y, z, w, d, h) in enumerate([
        (0, -0.02, -1.91, 3.48, 2.32, 0.06), (0, 1.11, -1.10, 3.48, 0.06, 1.66),
        (-1.71, -0.02, -1.10, 0.06, 2.32, 1.66), (1.71, -0.02, -1.10, 0.06, 2.32, 1.66),
    ]):
        grow(box('Membrane', (w, d, h), (x, y, z), M['membrane']), 275 + i * 12, 315 + i * 12, 0 if i < 2 else 2)

    # FAILURE #2 (f360..535): Fractured concrete collapse + crisp centered 3D "40 TONS" label
    rng = random.Random(42)
    for ix in range(5):
        for iy in range(2):
            cx, cy = -1.32 + ix * 0.66, -0.56 + iy * 1.10
            slab = box(f'SlabChunk_{ix}_{iy}', (0.64, 1.08, 0.14), (cx, cy, -0.32), M['concrete'], 0.01)
            show(slab, 360, 540)
            drop_z, delay = -1.62 + rng.uniform(-0.12, 0.18), abs(ix - 2) * 5
            tilt_x, tilt_y = rng.uniform(-0.55, 0.55), (0.48 if ix < 2 else -0.48) + rng.uniform(-0.2, 0.2)
            keys(slab, 'location', (360, (cx, cy, -0.32)), (435 + delay, (cx, cy, -0.32)),
                 (450 + delay, (cx * 0.94, cy, -0.52)), (482 + delay, (cx * 0.86, cy * 0.92, drop_z)))
            keys(slab, 'rotation_euler', (435 + delay, (0, 0, 0)),
                 (450 + delay, (tilt_x * 0.3, tilt_y * 0.4, 0)), (482 + delay, (tilt_x, tilt_y, rng.uniform(-0.3, 0.3))))
    soil_load = box('HeavySoilLoad', (3.44, 2.30, 0.42), (0, -0.02, -0.04), M['soil'])
    move(soil_load, 390, 434, (0, 0, 2.4))
    show(soil_load, 390, 540)
    keys(soil_load, 'location', (434, (0, -0.02, -0.04)), (484, (0, -0.02, -0.78)))
    add_3d_label('40 TONS', (0.0, -1.15, 0.05), (84, 0, 0), 0.22, M['label_gold'], 425, 530)

    # FIX #2 (f540..735): Reinforced vault + steel I-beams + rebar
    grow(box('VaultFloor', (3.34, 2.20, 0.24), (0, -0.02, -1.76), M['concrete']), 540, 575)
    for j, (x, y, w, d) in enumerate([(0, 0.98, 3.34, 0.20), (-1.57, -0.08, 0.20, 2.12), (1.57, -0.08, 0.20, 2.12)]):
        grow(box('VaultWall', (w, d, 1.48), (x, y, -0.92), M['concrete']), 565 + j * 12, 608 + j * 12)
    for i in range(6):
        move(box('SteelIBeam', (0.09, 2.16, 0.18), (-1.30 + i * 0.52, -0.04, -0.26), M['i_beam'], 0.008), 610 + i * 7, 645 + i * 7, (0, 0, 2.4))
    for i in range(5):
        move(cyl('VaultRebar', 0.024, 3.24, (0, -0.92 + i * 0.45, -0.15), M['steel'], (0, 90, 0)), 650 + i * 6, 682 + i * 6, (0, 0, 2.1))
    grow(box('VaultRoof', (3.42, 2.28, 0.24), (0, -0.02, -0.07), M['concrete']), 685, 730)

    # FAILURE #3 (f735..960): Volumetric CO2 Mist + Air Scrubber + centered 3D labels
    move(box('BlastHatch', (0.86, 0.86, 0.09), (-0.92, 0.25, 0.09), M['hatch'], 0.015), 730, 760, (0, 0, 1.8))
    show(box('CO2Volume', (2.94, 1.94, 1.34), (0, -0.04, -0.98), M['co2_volumetric']), 740, 965)
    add_3d_label('CO2 DANGER', (0.0, -1.15, -0.15), (86, 0, 0), 0.19, M['label_gold'], 755, 855)
    build_air_circuit(M)
    add_3d_label('HEPA FILTER', (0.0, -0.65, -0.68), (88, 0, 0), 0.20, M['label_cyan'], 885, 975)

    # INTERIOR PROPS + ANIMATED CARTOON GUY & CUTE PUG + NEIGHBOR ON LAWN!
    for i in range(8):
        grow(box('BunkerFloor', (2.92, 0.23, 0.06), (0, -0.88 + i * 0.24, -1.61), M['wood'], 0.004), 965 + i * 4, 992 + i * 4, 0)
    import_gltf_prop('Sofa_01', (-0.82, 0.30, -1.58), 0.70, 0, 995, 1030, (0, -2.0, 0))
    import_gltf_prop('Shelf_01', (1.06, 0.52, -1.58), 1.15, 0, 1012, 1048, (0, -2.0, 0))
    import_gltf_prop('ammo_box', (0.42, 0.48, -1.58), 0.34, 22, 1025, 1058, (0, -2.0, 0))
    import_gltf_prop('Lantern_01', (-0.32, -0.28, -1.58), 0.32, 0, 1035, 1068, (0, -2.0, 0))
    spawn_character('male_casual', 'Man_Clapping', (0.02, 0.05, -1.58), 1.06, 12, 1045, 1080, (0, -2.0, 0))
    spawn_character('pug', 'Jump', (0.58, -0.22, -1.58), 0.38, -24, 1052, 1085, (0, -2.0, 0))

    move(box('CutawayGlass', (3.08, 0.045, 1.52), (0, -1.16, -0.94), M['bunker_glass']), 1090, 1140, (0, 0, 4.4))
    move(box('GlassTrim', (3.08, 0.075, 0.03), (0, -1.16, -0.17), M['steel']), 1090, 1140, (0, 0, 4.4))
    grow(box('CamoGrass', (3.66, 2.44, 0.14), (0, 0, 0.08), M['grass']), 1155, 1235, 0)
    spawn_character('female_casual', 'Female_Walk', (1.55, 0.30, 0.15), 1.18, -90, 1238, 1245, None,
                    walk_end_xyz=(-1.35, 0.30, 0.15), walk_end_f=1440)

    # GOLDEN HOUR LIGHTS + SUN
    def bunker_light(name, xyz, color, energy):
        data = bpy.data.lights.new(name, 'POINT')
        data.color, data.shadow_soft_size, data.specular_factor = color, 0.28, 0
        keys(data, 'energy', (1, 0), (980, 0), (1025, energy * 0.45), (1220, energy * 0.45), (1310, energy))
        obj = bpy.data.objects.new(name, data)
        obj.location = xyz
        scene.collection.objects.link(obj)
    for x in (-0.95, 0.95):
        bunker_light('BunkerWarm', (x, -0.15, -0.45), (1.0, 0.74, 0.38), 85)
        light('YardLantern', (x * 2.1, 2.25, 0.65), (1.0, 0.54, 0.20), 42)
    bunker_light('LanternGlow', (-0.32, -0.28, -1.32), (1.0, 0.68, 0.28), 38)
    sun = next(o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN')
    sun.data.animation_data_clear()
    sun.animation_data_clear()
    keys(sun, 'rotation_euler', (1, (0.67, -0.45, -0.55)), (1210, (0.67, -0.45, -0.55)), (1350, (1.22, -0.44, -0.70)))
    keys(sun.data, 'color', (1, (1.0, 0.94, 0.82)), (1210, (1.0, 0.94, 0.82)), (1350, (1.0, 0.52, 0.24)))
    bg = scene.world.node_tree.nodes.get('Background').inputs['Strength']
    scene.world.node_tree.animation_data_clear()
    keys(bg, 'default_value', (1, 1.04), (1210, 1.04), (1350, 0.58))
    setup_director_cameras(scene)


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    mode = args[1]
    scene, _, _, M = world(0)
    scene.frame_end = 1440
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45
    if '--preview' in args:
        scene.render.resolution_x, scene.render.resolution_y = 540, 960
        scene.eevee.taa_render_samples = 4
    build_bunker_v2(M, scene)
    a, b = int(mode), int(args[2])
    step = 2 if '--preview' in args else 1
    for frame in range(a, b + 1, step):
        scene.frame_set(frame)
        scene.render.filepath = str(out / f'frame_{frame:04d}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
