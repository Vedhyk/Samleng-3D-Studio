"""48-second Audio-Driven Home Solar V3 Cutaway (reads locked beat frames from timings.json!).
Modeled from Gate 0 reference diagrams: white gable house cutaway, 8 PV panels on rails, DC conduit,
hybrid inverter, home battery wall, smart grid meter + utility pole, living room + animated guy & Pug."""
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_world import box, cyl, keys, move, show, grow
from char_presets import import_gltf_prop, spawn_character
from pool_full_50s import setup_world_and_camera
from pool_materials import build_material_palette, make_pbr_mat, hex_rgba


def make_solar_mats(M):
    M['wall_white'] = make_pbr_mat('wall_white', None, '#F2F4F7', roughness=0.62)
    M['roof_slate'] = make_pbr_mat('roof_slate', None, '#2E3744', roughness=0.52)
    M['pv_cell'] = make_pbr_mat('pv_cell', None, '#102A5C', metallic=0.35, roughness=0.14)
    M['alu_frame'] = make_pbr_mat('alu_frame', None, '#C8D2DC', metallic=0.88, roughness=0.26)
    M['inverter'] = make_pbr_mat('inverter', None, '#E6ECF2', roughness=0.32)
    M['battery'] = make_pbr_mat('battery', None, '#1E2530', roughness=0.35)
    M['pole_wood'] = make_pbr_mat('pole_wood', None, '#5B4332', roughness=0.85)
    M['dc_glow'] = make_pbr_mat('dc_glow', None, '#FFB800', emission=5.5, roughness=0.2)
    M['ac_glow'] = make_pbr_mat('ac_glow', None, '#25F4FF', emission=5.5, roughness=0.2)
    M['export_glow'] = make_pbr_mat('export_glow', None, '#3BFF6E', emission=5.5, roughness=0.2)
    M['tv_screen'] = make_pbr_mat('tv_screen', None, '#38C8FF', emission=0.0, roughness=0.15)
    M['spark_red'] = make_pbr_mat('spark_red', None, '#FF331F', emission=8.0, roughness=0.2)
    M['bat_bar'] = make_pbr_mat('bat_bar', None, '#3BFF6E', emission=4.0, roughness=0.2)


def add_energy_orbs(name, pts, mat, start_f, end_f, count=5, dur=42):
    route = [Vector(p) for p in pts]
    lengths = [(b - a).length for a, b in zip(route, route[1:])]
    total = sum(lengths)
    span = max(1, end_f - start_f)
    for n in range(count):
        f0 = start_f + int(n * span / count)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.068)
        orb = bpy.context.object
        orb.name = f'{name}_{n}'
        orb.data.materials.append(mat)
        show(orb, f0, min(end_f, f0 + dur))
        for i in range(dur):
            if f0 + i > end_f:
                break
            d = total * i / max(1, dur - 1)
            for j, L in enumerate(lengths):
                if d <= L or j == len(lengths) - 1:
                    keys(orb, 'location', (f0 + i, route[j].lerp(route[j + 1], min(1.0, d / max(1e-4, L)))))
                    break
                d -= L


def build_house_shell(M):
    """White modern gable-roof cutaway house matching Gate 0 reference diagrams #1 & #2."""
    box('Lawn', (30, 24, 0.2), (0, 6.0, -0.1), M['grass'])
    box('Foundation', (5.4, 3.0, 0.22), (0, 0.2, 0.11), M['concrete'])
    box('FloorWood', (3.4, 2.5, 0.08), (0.75, 0.2, 0.24), M['wood'])
    # Back wall, left utility wall, right wall, partition between utility bay & living room
    box('BackWall', (5.2, 0.18, 2.25), (0, 1.55, 1.32), M['wall_white'])
    box('LeftWall', (0.18, 2.75, 2.25), (-2.52, 0.25, 1.32), M['wall_white'])
    box('RightWall', (0.18, 2.75, 2.25), (2.52, 0.25, 1.32), M['wall_white'])
    box('UtilityDivider', (0.14, 2.55, 2.22), (-0.98, 0.28, 1.31), M['wall_white'])
    # Pitched gable roof (front slope tilted toward sun for solar panels + back slope)
    front_roof = box('RoofFront', (5.6, 1.95, 0.14), (0, -0.35, 2.86), M['roof_slate'])
    front_roof.rotation_euler = (math.radians(-26), 0, 0)
    back_roof = box('RoofBack', (5.6, 1.95, 0.14), (0, 1.28, 2.86), M['roof_slate'])
    back_roof.rotation_euler = (math.radians(26), 0, 0)
    # Exterior utility grid pole on far left
    cyl('GridPole', 0.09, 4.4, (-3.65, 0.4, 2.2), M['pole_wood'])
    box('CrossArm', (0.95, 0.10, 0.10), (-3.65, 0.4, 4.05), M['pole_wood'])


def setup_director_cameras(scene, B):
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

    c_wide = make_cam('CamWide', 34, 6.3, [(1, (1.8, -8.2, 2.7)), (720, (-1.8, -8.0, 2.9)), (1440, (1.6, -8.4, 2.5))],
                      [(1, (0, 0.2, 1.55)), (720, (-0.2, 0.2, 1.55)), (1440, (0, 0.2, 1.45))])
    c_roof = make_cam('CamRoof', 36, 5.0, [(1, (0.9, -4.8, 6.2)), (500, (-0.9, -4.6, 6.0))],
                      [(1, (0.15, -0.25, 2.85)), (500, (0.15, -0.25, 2.85))])
    # Tight close-up on Utility Wall (Inverter + Battery + TV Spark with shake!)
    f_fry = B['DCFry'][0] + 40
    tight_locs = [(1, (0.8, -4.6, 1.35)), (f_fry - 2, (0.8, -4.4, 1.35))]
    for i in range(1, 12):
        amp = 0.12 * math.exp(-i * 0.25)
        tight_locs.append((f_fry + i * 2, (0.8 + amp * math.sin(i * 3.1), -4.4, 1.35 + amp * math.cos(i * 2.7))))
    tight_locs.extend([(B['Inverter'][0], (-1.65, -4.3, 1.45)), (B['Battery'][0], (-1.65, -4.2, 1.15)), (B['Export'][0], (-2.5, -5.2, 1.65))])
    c_tight = make_cam('CamTight', 42, 4.5, tight_locs,
                       [(1, (0.8, 0.5, 1.15)), (f_fry, (0.85, 1.1, 1.25)), (B['Inverter'][0], (-1.75, 0.5, 1.35)),
                        (B['Battery'][0], (-1.75, 0.5, 0.95)), (B['Export'][0], (-2.75, 0.4, 1.75))])
    c_hero = make_cam('CamHero', 36, 4.2, [(B['Twist1'][0], (1.8, -7.2, 2.2)), (1440, (-1.4, -6.5, 1.8))],
                      [(B['Twist1'][0], (0.1, 0.2, 1.4)), (1440, (0.1, 0.2, 1.45))])

    cuts = [
        (1, c_wide), (B['FlatRoof'][0], c_roof), (B['Tilt'][0], c_roof),
        (B['DCFry'][0], c_tight), (B['Inverter'][0], c_tight), (B['Night'][0], c_wide),
        (B['Battery'][0], c_tight), (B['Grid'][0], c_wide), (B['Export'][0], c_tight),
        (B['Twist1'][0], c_hero),
    ]
    scene.timeline_markers.clear()
    for frame, cam in cuts:
        scene.timeline_markers.new(f'Cut_{frame}', frame=frame).camera = cam
    scene.camera = c_wide


def build_solar_scene(scene, B):
    M = build_material_palette(1440)
    make_solar_mats(M)
    build_house_shell(M)

    # 1. SOLAR PANELS (8 dark-blue silver-framed PV panels on aluminum rails)
    f_flat, f_tilt = B['FlatRoof'][0], B['Tilt'][0]
    for ry in (-0.82, 0.08):
        rail = box('AluRail', (4.6, 0.07, 0.06), (0.15, ry, 2.75 - ry * 0.48), M['alu_frame'])
        rail.rotation_euler = (math.radians(-26), 0, 0)
        move(rail, f_tilt, f_tilt + 24, (0, 0, 1.8))
    for r in range(2):
        for c in range(4):
            px, py = -1.35 + c * 1.0, -0.82 + r * 0.90
            pz = 2.86 - py * 0.48
            frame = box(f'PVFrame_{r}_{c}', (0.94, 0.84, 0.05), (px, py, pz), M['alu_frame'])
            cell = box(f'PVCell_{r}_{c}', (0.88, 0.78, 0.055), (px, py, pz + 0.005), M['pv_cell'])
            for obj in (frame, cell):
                # Start flat/poorly angled during FlatRoof beat, snap cleanly onto tilted roof rails on Tilt beat!
                keys(obj, 'rotation_euler', (1, (math.radians(-26), 0, 0)), (f_flat - 1, (math.radians(-26), 0, 0)),
                     (f_flat, (0, 0, 0)), (f_tilt - 1, (0, 0, 0)), (f_tilt + 22, (math.radians(-26), 0, 0)))

    # 2. UTILITY WALL COMPONENTS: DC Conduit -> Hybrid Inverter -> Battery Bank -> Smart Meter
    f_inv, f_bat, f_exp = B['Inverter'][0], B['Battery'][0], B['Export'][0]
    dc_pts = [(-1.85, -0.3, 2.95), (-2.38, -0.3, 2.95), (-2.38, 0.4, 2.15), (-1.78, 1.25, 1.62)]
    for a, b in zip(dc_pts, dc_pts[1:]):
        va, vb = Vector(a), Vector(b)
        p = cyl('DCConduit', 0.036, (vb - va).length + 0.02, (va + vb) * 0.5, M['pipe_orange'])
        p.rotation_euler = (vb - va).to_track_quat('Z', 'Y').to_euler()
    move(box('HybridInverter', (0.52, 0.22, 0.68), (-1.78, 1.32, 1.62), M['inverter'], 0.02), f_inv, f_inv + 28, (0, -1.8, 0))
    move(box('InverterScreen', (0.28, 0.04, 0.16), (-1.78, 1.20, 1.72), M['ac_glow']), f_inv + 12, f_inv + 34, (0, -1.8, 0))
    move(box('BatteryWall', (0.64, 0.24, 0.92), (-1.78, 1.32, 0.72), M['battery'], 0.02), f_bat, f_bat + 30, (0, -1.8, 0))
    for k in range(3):
        grow(box(f'BatBar_{k}', (0.36, 0.03, 0.08), (-1.78, 1.19, 0.50 + k * 0.20), M['bat_bar']), f_bat + 28 + k * 14, f_bat + 46 + k * 14, 0)
    move(box('SmartMeter', (0.28, 0.16, 0.34), (-2.64, 0.40, 1.65), M['inverter'], 0.015), f_exp - 15, f_exp + 12, (-1.2, 0, 0))
    grid_pts = [(-1.78, 1.25, 1.62), (-2.64, 0.40, 1.65), (-2.64, 0.40, 3.85), (-3.65, 0.40, 4.02)]
    for a, b in zip(grid_pts, grid_pts[1:]):
        va, vb = Vector(a), Vector(b)
        p = cyl('GridWire', 0.024, (vb - va).length + 0.01, (va + vb) * 0.5, M['alu_frame'])
        p.rotation_euler = (vb - va).to_track_quat('Z', 'Y').to_euler()

    # 3. LIVING ROOM INTERIOR: CC0 Sofa, Shelf, Lantern, Wall TV + Animated Guy & Pug!
    import_gltf_prop('Sofa_01', (0.25, 0.65, 0.28), 0.76, 0, 1, 2, None)
    import_gltf_prop('Shelf_01', (1.92, 0.95, 0.28), 1.24, 0, 1, 2, None)
    import_gltf_prop('Lantern_01', (-0.35, 0.15, 0.28), 0.34, 0, 1, 2, None)
    spawn_character('male_casual', 'Man_Clapping', (0.95, 0.35, 0.28), 1.12, -12, 1, 2, None)
    spawn_character('pug', 'Jump', (1.48, -0.05, 0.28), 0.40, -28, 1, 2, None)
    box('TVFrame', (0.92, 0.06, 0.56), (0.85, 1.42, 1.35), M['battery'], 0.015)
    box('TVScreen', (0.84, 0.04, 0.48), (0.85, 1.38, 1.35), M['tv_screen'])

    # TV screen glow & red fried spark during DCFry beat!
    bs_tv = M['tv_screen'].node_tree.nodes.get('Principled BSDF')
    bs_tv.inputs['Emission Color'].default_value = hex_rgba('#38C8FF')
    f_fry, f_night = B['DCFry'][0], B['Night'][0]
    keys(bs_tv.inputs['Emission Strength'], 'default_value',
         (1, 3.0), (f_fry + 20, 3.0), (f_fry + 32, 0.0), (f_inv + 30, 0.0), (f_inv + 45, 3.5),
         (f_night + 12, 3.5), (f_night + 24, 0.0), (f_bat + 35, 0.0), (f_bat + 50, 4.0))
    for k, dx in enumerate((-0.22, 0.0, 0.24)):
        sp = box(f'Spark_{k}', (0.14, 0.14, 0.14), (0.85 + dx, 1.22, 1.35 + (k % 2) * 0.14), M['spark_red'])
        show(sp, f_fry + 30 + k * 4, f_fry + 62 + k * 4)

    # 4. ANIMATED ENERGY FLOW ORBS (DC yellow -> AC cyan -> Grid export green!)
    ac_pts = [(-1.78, 1.25, 1.62), (-0.98, 1.25, 1.62), (0.85, 1.25, 1.35)]
    add_energy_orbs('DCFlow', dc_pts, M['dc_glow'], f_tilt + 20, f_night + 10, count=8, dur=38)
    add_energy_orbs('ACFlow', ac_pts, M['ac_glow'], f_inv + 30, 1440, count=10, dur=34)
    add_energy_orbs('GridExport', grid_pts, M['export_glow'], f_exp, 1440, count=7, dur=42)

    # 5. SUNSET BLACKOUT -> BATTERY NIGHT GLOW -> SUNNY GOLDEN REVEAL!
    home_light = bpy.data.lights.new('LivingWarm', 'POINT')
    home_light.color, home_light.shadow_soft_size, home_light.specular_factor = (1.0, 0.78, 0.42), 0.35, 0
    keys(home_light, 'energy', (1, 95), (f_fry + 25, 95), (f_fry + 35, 0), (f_inv + 35, 0), (f_inv + 50, 110),
         (f_night + 10, 110), (f_night + 25, 0), (f_bat + 35, 0), (f_bat + 55, 140))
    hl_obj = bpy.data.objects.new('LivingWarm', home_light)
    hl_obj.location = (0.75, 0.15, 1.85)
    scene.collection.objects.link(hl_obj)

    sun = next(o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN')
    sun.data.animation_data_clear()
    sun.animation_data_clear()
    keys(sun, 'rotation_euler', (1, (0.62, -0.45, -0.55)), (f_night - 15, (0.62, -0.45, -0.55)),
         (f_night + 25, (1.52, -0.25, -0.75)), (B['Grid'][0] - 10, (1.52, -0.25, -0.75)), (B['Grid'][0] + 30, (0.78, -0.45, -0.55)))
    keys(sun.data, 'energy', (1, 4.5), (f_night - 15, 4.5), (f_night + 25, 0.15), (B['Grid'][0] - 10, 0.15), (B['Grid'][0] + 30, 4.8))
    bg = scene.world.node_tree.nodes.get('Background').inputs['Strength']
    scene.world.node_tree.animation_data_clear()
    keys(bg, 'default_value', (1, 1.05), (f_night - 15, 1.05), (f_night + 25, 0.08), (B['Grid'][0] - 10, 0.08), (B['Grid'][0] + 30, 0.95))
    setup_director_cameras(scene, B)


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    timings = json.loads(Path(args[0]).read_text())
    out = Path(args[1])
    out.mkdir(parents=True, exist_ok=True)
    a, b = int(args[2]), int(args[3])
    scene, _, _ = setup_world_and_camera(20)
    scene.frame_end = timings['total_frames']
    scene.render.image_settings.compression = 12
    scene.view_settings.exposure = 0.55
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45
    if '--preview' in args:
        scene.render.resolution_x, scene.render.resolution_y = 540, 960
        scene.eevee.taa_render_samples = 4
    build_solar_scene(scene, timings['beats'])
    step = 2 if '--preview' in args else 1
    for frame in range(a, b + 1, step):
        scene.frame_set(frame)
        scene.render.filepath = str(out / f'frame_{frame:04d}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
