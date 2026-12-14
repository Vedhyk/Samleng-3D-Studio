"""Rice Cooker Curie-Point Magnet V3 Cutaway Scene (Blender 5.3.1, audio-driven + wordOnsets + Scene QA)."""
import json
import math
import sys
from pathlib import Path
import bpy

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_world as bw
import char_presets as cp
import lookdev
import pool_materials as pm
import scene_qa
import v3_engine


def _setup_world(scene, timings, preview):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new('Camera')
    cam_obj = bpy.data.objects.new('Camera', cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.fps = int(timings.get('fps', 30))
    scene.frame_start, scene.frame_end = 1, int(timings['total_frames'])
    v3_engine.configure_fast_eevee(scene, preview=preview, raytracing=False)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'

    w = bpy.data.worlds.new('KitchenWorld')
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out, bg, sky = nt.nodes.new('ShaderNodeOutputWorld'), nt.nodes.new('ShaderNodeBackground'), nt.nodes.new('ShaderNodeTexSky')
    sky.sun_elevation, sky.sun_rotation = math.radians(24), math.radians(40)
    bg.inputs['Strength'].default_value = 0.85
    nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    sun = bpy.data.lights.new('KeySun', 'SUN')
    sun.energy, sun.angle = 2.8, math.radians(2.2)
    sobj = bpy.data.objects.new('KeySun', sun)
    sobj.rotation_euler = (math.radians(52), math.radians(15), math.radians(-28))
    scene.collection.objects.link(sobj)
    lookdev.add_rim_light(scene, location=(-3.4, 3.2, 3.0), energy=120.0)
    return scene


def _mats():
    m = {
        'counter': lookdev.apply_anti_plastic(pm.make_pbr_mat('rc_counter', None, '#D8CFC2', roughness=0.46), 0.46, 0.08, 0.02),
        'wall': lookdev.apply_anti_plastic(pm.make_pbr_mat('rc_wall', None, '#E9E4DC', roughness=0.78), 0.78, 0.06, 0.01),
        'cab': lookdev.apply_anti_plastic(pm.make_pbr_mat('rc_cab', None, '#5B4332', roughness=0.58), 0.58, 0.08, 0.03),
        'shell': lookdev.apply_anti_plastic(pm.make_pbr_mat('rc_shell', None, '#B82924', roughness=0.28), 0.28, 0.05, 0.01),
        'metal': pm.make_pbr_mat('rc_metal', None, '#C8CFD8', metallic=0.88, roughness=0.22),
        'dark': pm.make_pbr_mat('rc_dark', None, '#1A1E26', roughness=0.45),
        'spring': pm.make_pbr_mat('rc_spring', None, '#D4DCE6', metallic=0.92, roughness=0.16),
        'ferrite': pm.make_pbr_mat('rc_ferrite', None, '#3B424E', metallic=0.45, roughness=0.40),
        'magnet': pm.make_pbr_mat('rc_magnet', None, '#FF3B30', metallic=0.35, roughness=0.24),
        'rice': lookdev.apply_anti_plastic(pm.make_pbr_mat('rc_rice', None, '#F7F3E6', roughness=0.62), 0.62, 0.10, 0.04),
        'water': pm.make_water_mat('rc_water'),
        'oil': pm.make_pbr_mat('rc_oil', None, '#F2B824', roughness=0.08),
    }
    for key, col in (('heater', (1.0, 0.34, 0.04, 1.0)), ('led_cook', (1.0, 0.28, 0.08, 1.0)), ('led_warm', (0.12, 0.92, 0.38, 1.0))):
        mat = bpy.data.materials.new(f'rc_{key}')
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Base Color'].default_value = col
        bsdf.inputs['Emission Color'].default_value = col
        bsdf.inputs['Emission Strength'].default_value = 0.2
        m[key] = mat
    return m


def _build_kitchen_backdrop(m):
    bw.box('KitchenFloor', (18, 14, 0.2), (0, 2.0, -0.95), m['dark'])
    bw.box('KitchenCounter', (5.4, 2.2, 0.90), (0, 0.3, -0.45), m['counter'])
    bw.box('CounterTopTrim', (5.44, 2.24, 0.06), (0, 0.3, -0.02), m['metal'])
    bw.box('KitchenWall', (12, 0.2, 6.0), (0, 1.5, 2.1), m['wall'])
    bw.box('UpperCabinet', (4.6, 0.7, 1.2), (-0.8, 1.15, 2.4), m['cab'])
    bw.box('TileStrip', (6.0, 0.04, 0.04), (0, 1.39, 0.75), m['metal'])


def _add_bevel(obj, width=0.012, segs=3):
    """Subtle rounded edges so hardware catches studio rim highlights (bsa/blender/look.py)."""
    mod = obj.modifiers.new('Bevel', 'BEVEL')
    mod.width, mod.segments, mod.limit_method = width, segs, 'ANGLE'
    return obj


def _build_cooker(m):
    # Outer cutaway shell (220 deg open toward -Y camera so interior is clearly visible!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.78, depth=0.92, location=(0, 0, 0.46))
    shell = bpy.context.active_object
    shell.name = 'CookerShell'
    shell.data.materials.append(m['shell'])
    # Front cutaway window box using Boolean applied immediately (cuts all the way down so magnet & spring are 100% visible!)
    bw.box('CutBox', (1.22, 1.30, 1.25), (0.0, -0.58, 0.56), m['dark'])
    cut = bpy.data.objects['CutBox']
    mod = shell.modifiers.new('Cut', 'BOOLEAN')
    mod.operation, mod.object = 'DIFFERENCE', cut
    bpy.context.view_layer.objects.active = shell
    bpy.ops.object.modifier_apply(modifier='Cut')
    bpy.data.objects.remove(cut, do_unlink=True)
    _add_bevel(shell, 0.012, 2)

    # Intact Front Door + Domed Lid + Steam Vent + Side Handles (shown WHOLE in Beat 1, lifted/opened at Beat 2!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.785, depth=0.92, location=(0, 0, 0.46))
    front_door = bpy.context.active_object
    front_door.name = 'CookerFrontIntact'
    front_door.data.materials.append(m['shell'])
    bw.box('BackKeep', (1.70, 1.40, 1.20), (0.0, 0.45, 0.50), m['dark'])
    md_f = front_door.modifiers.new('KeepFront', 'BOOLEAN')
    md_f.operation, md_f.object = 'DIFFERENCE', bpy.data.objects['BackKeep']
    bpy.context.view_layer.objects.active = front_door
    bpy.ops.object.modifier_apply(modifier='KeepFront')
    bpy.data.objects.remove(bpy.data.objects['BackKeep'], do_unlink=True)

    bw.cyl('CookerLid', 0.79, 0.12, (0, 0, 0.98), m['metal'])
    _add_bevel(bpy.data.objects['CookerLid'], 0.018, 3)
    bw.cyl('LidSteamVent', 0.10, 0.06, (-0.18, -0.15, 1.06), m['dark'])
    bw.box('LidHandle', (0.34, 0.10, 0.08), (0.0, 0.0, 1.08), m['dark'])
    bw.box('SideHandleL', (0.14, 0.22, 0.08), (-0.82, 0.0, 0.76), m['dark'])
    bw.box('SideHandleR', (0.14, 0.22, 0.08), (0.82, 0.0, 0.76), m['dark'])

    # 3D Pressing Hand (arm + palm + pointing index finger) that clicks CookLever down in Beat 1!
    skin = pm.make_pbr_mat('rc_skin', None, '#E8B89A', roughness=0.55)
    hand_root = bpy.data.objects.new('PressHand', None)
    bpy.context.scene.collection.objects.link(hand_root)
    bw.box('HandPalm', (0.16, 0.22, 0.07), (0.0, 0.0, 0.0), skin).parent = hand_root
    bw.cyl('HandFinger', 0.028, 0.16, (0.0, 0.15, -0.01), skin).parent = hand_root
    bpy.data.objects['HandFinger'].rotation_euler = (math.radians(82), 0, 0)
    bw.cyl('HandArm', 0.055, 0.45, (0.0, -0.28, 0.04), skin).parent = hand_root
    bpy.data.objects['HandArm'].rotation_euler = (math.radians(80), 0, 0)

    # Inner pot (cutaway front too, hollow interior r=0.56)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.64, depth=0.72, location=(0, 0, 0.64))
    pot = bpy.context.active_object
    pot.name = 'InnerPot'
    pot.data.materials.append(m['metal'])
    bw.cyl('PotHollow', 0.56, 0.70, (0, 0, 0.68), m['dark'])
    bw.box('PotCut', (1.12, 1.05, 0.80), (0.0, -0.52, 0.66), m['dark'])
    for nm in ('PotHollow', 'PotCut'):
        md = pot.modifiers.new(nm, 'BOOLEAN')
        md.operation, md.object = 'DIFFERENCE', bpy.data.objects[nm]
        bpy.context.view_layer.objects.active = pot
        bpy.ops.object.modifier_apply(modifier=nm)
        bpy.data.objects.remove(bpy.data.objects[nm], do_unlink=True)

    # Heating ring + thermostat cup + ferrite + permanent magnet + spring + lever (spacious visible chamber!)
    bw.cyl('HeaterRing', 0.52, 0.05, (0, 0, 0.30), m['heater'])
    bw.cyl('ThermostatCup', 0.18, 0.04, (0, 0, 0.28), m['metal'])
    bw.cyl('FerriteCore', 0.14, 0.05, (0, 0, 0.25), m['ferrite'])
    bw.cyl('PermMagnet', 0.13, 0.06, (0, 0, 0.14), m['magnet'])
    bw.cyl('ReturnSpring', 0.065, 0.13, (0, 0, 0.08), m['spring'])
    bw.box('CookLever', (0.38, 0.07, 0.05), (0.20, -0.68, 0.15), m['dark'])
    bw.box('LedCook', (0.10, 0.03, 0.05), (-0.52, -0.62, 0.22), m['led_cook'])
    bw.box('LedWarm', (0.10, 0.03, 0.05), (-0.38, -0.68, 0.22), m['led_warm'])

    # Rice + Water + Oil disc (r=0.52 < 0.56 inner pot wall = ZERO z-fighting!)
    bw.cyl('RiceBed', 0.52, 0.18, (0, 0, 0.44), m['rice'])
    bw.cyl('WaterFill', 0.52, 0.18, (0, 0, 0.60), m['water'])
    bw.cyl('OilFill', 0.50, 0.10, (0, 0, 0.56), m['oil'])
    bubbles = []
    for i in range(10):
        ang = i * 0.628
        r = 0.18 + (i % 3) * 0.13
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.032, location=(math.cos(ang) * r, math.sin(ang) * r * 0.6, 0.48))
        b = bpy.context.active_object
        b.name = f'Bubble_{i}'
        b.data.materials.append(m['water'])
        bubbles.append(b)
    return bubbles


def animate_scene(scene, timings, preview):
    m = _mats()
    _build_kitchen_backdrop(m)
    bubbles = _build_cooker(m)
    cp.spawn_character('female_casual', 'Idle', (-1.28, 0.20, -0.95), 1.72, 28, 1, timings['total_frames'], slide_offset=None)

    beats = timings['beats']
    f_hook = beats['hook'][0]
    f_boil = beats['boil'][0]
    f_spike = beats['spike'][0]
    f_curie = beats['curie'][0]
    f_snap = beats['snap'][0]
    f_twist = beats['twist'][0]
    f_end = timings['total_frames']

    # Word-onset locked triggers!
    f_100 = lookdev.word_frame(timings, '100', f_boil + 60)
    f_103 = lookdev.word_frame(timings, '103', f_spike + 55)
    f_snaps = lookdev.word_frame(timings, 'snaps', f_snap + 20)
    f_drops = f_snaps - 1
    f_oil = lookdev.word_frame(timings, 'oil', f_twist + 10, stage='twist')
    f_trip = lookdev.word_frame(timings, 'trips', f_twist + 180, stage='twist')

    # Heater & LED emissions
    h_em = m['heater'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    c_em = m['led_cook'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    w_em = m['led_warm'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    bw.keys(h_em, 'default_value', (1, 0.2), (f_hook + 30, 3.6), (f_snaps - 1, 3.8), (f_snaps + 2, 0.2), (f_oil, 2.8), (f_end, 0.4))
    bw.keys(c_em, 'default_value', (1, 0.1), (f_hook + 30, 3.2), (f_snaps - 1, 3.2), (f_snaps + 2, 0.1))
    bw.keys(w_em, 'default_value', (1, 0.1), (f_snaps, 0.1), (f_snaps + 3, 3.2), (f_end, 3.2))

    # Ferrite magnet glow at 103C Curie point!
    lookdev.pulse_part_glow(bpy.data.objects['FerriteCore'], f_103 - 10, f_snaps, color='#FF3322', strength=3.6, culprit=True)

    # Lever, PermMagnet, Water & Oil motion + Whole Cooker -> Cutaway Reveal + Hand Click!
    lever, pmag, spr = bpy.data.objects['CookLever'], bpy.data.objects['PermMagnet'], bpy.data.objects['ReturnSpring']
    water, oil = bpy.data.objects['WaterFill'], bpy.data.objects['OilFill']
    hand = bpy.data.objects['PressHand']
    bw.keys(hand, 'location',
            (1, (0.20, -1.25, 0.46)), (22, (0.20, -0.92, 0.30)),
            (f_hook + 28, (0.20, -0.92, 0.20)), (f_hook + 46, (0.20, -1.45, 0.45)))
    scene_qa.key_vis_recursive(hand, 1, False)
    scene_qa.key_vis_recursive(hand, f_hook + 52, True)
    for intact in ('CookerFrontIntact', 'CookerLid', 'LidSteamVent', 'LidHandle'):
        obj_i = bpy.data.objects[intact]
        scene_qa.key_vis_recursive(obj_i, 1, False)
        scene_qa.key_vis_recursive(obj_i, f_boil - 6, True)

    bw.keys(lever, 'location', (1, (0.20, -0.68, 0.25)), (f_hook + 28, (0.20, -0.68, 0.15)), (f_snaps - 1, (0.20, -0.68, 0.15)), (f_snaps + 3, (0.20, -0.68, 0.25)), (f_oil, (.2,-.68,.15)), (f_trip-1,(.2,-.68,.15)), (f_trip+3,(.2,-.68,.25)))
    bw.keys(pmag, 'location', (1, (0, 0, 0.13)), (f_hook + 28, (0, 0, 0.20)), (f_drops, (0, 0, 0.20)), (f_drops + 4, (0, 0, 0.11)), (f_oil,(0,0,.195)), (f_trip-1,(0,0,.195)), (f_trip+3,(0,0,.11)))
    bw.keys(spr, 'scale', (1, (1, 1, 1.0)), (f_hook + 28, (1, 1, 0.65)), (f_drops, (1, 1, 0.65)), (f_drops + 4, (1, 1, 1.1)), (f_oil,(1,1,.65)), (f_trip-1,(1,1,.65)), (f_trip+3,(1,1,1.1)))
    bw.keys(water, 'scale', (1, (1, 1, 1.0)), (f_100, (1, 1, 0.92)), (f_spike + 20, (1, 1, 0.35)), (f_103, (1, 1, 0.02)))
    scene_qa.key_vis_recursive(water, 1, False)
    scene_qa.key_vis_recursive(water, f_103 + 2, True)
    scene_qa.key_vis_recursive(oil, 1, True)
    scene_qa.key_vis_recursive(oil, f_oil, False)
    scene_qa.key_vis_recursive(bpy.data.objects['RiceBed'],1,False)
    scene_qa.key_vis_recursive(bpy.data.objects['RiceBed'],f_oil,True)

    for i, b in enumerate(bubbles):
        pts = [(1, (b.location.x, b.location.y, 0.44)), (f_boil, (b.location.x, b.location.y, 0.44))]
        for f in range(f_boil + 8, f_103, 18):
            pts.append((f, (b.location.x, b.location.y, 0.44 + ((i * 3 + f) % 10) * 0.022)))
        bw.keys(b, 'location', *pts)
        scene_qa.key_vis_recursive(b, 1, True)
        scene_qa.key_vis_recursive(b, f_boil, False)
        scene_qa.key_vis_recursive(b, f_103 + 2, True)

    # Multi-angle camera + organic drift (zero static dead frames!)
    cam = scene.camera
    cam.data.lens = 42.0
    tgt = bpy.data.objects.new('CamTarget', None)
    scene.collection.objects.link(tgt)
    con = cam.constraints.new('TRACK_TO')
    con.target, con.track_axis, con.up_axis = tgt, 'TRACK_NEGATIVE_Z', 'UP_Y'

    bw.keys(cam, 'location',
            (1, (-0.75, -3.55, 1.25)), (f_boil - 1, (0.15, -2.55, 0.95)),
            (f_boil, (0.12, -2.15, 0.88)), (f_spike - 1, (-0.12, -1.95, 0.80)),
            (f_spike, (0.06, -1.55, 0.42)), (f_curie - 1, (0.04, -1.30, 0.26)),
            (f_curie, (-0.14, -1.12, 0.20)), (f_snap - 1, (0.10, -1.12, 0.22)),
            (f_snap, (0.32, -2.15, 0.72)), (f_twist - 1, (0.20, -2.25, 0.76)),
            (f_twist, (-0.15, -2.45, 0.85)), (f_end, (-0.35, -3.05, 1.05)))
    bw.keys(tgt, 'location',
            (1, (-0.42, 0.0, 0.58)), (f_boil, (0.0, 0.0, 0.48)),
            (f_spike, (0.0, 0.0, 0.26)), (f_curie, (0.0, 0.0, 0.16)),
            (f_snap, (0.05, -0.1, 0.36)), (f_twist, (-0.1, 0.0, 0.50)), (f_end, (-0.25, 0.0, 0.54)))
    lookdev.add_organic_camera_drift(cam, 1, f_end, amp=0.014, step=12)

    qa = scene_qa.run_scene_qa(scene, 1, f_end, ['CookerShell', 'InnerPot', 'FerriteCore'], sample_step=24)
    print('RICE_COOKER_SCENE_QA:', json.dumps(qa))
    if not qa['ok']:
        raise RuntimeError('Scene QA failed: ' + '; '.join(qa['errors']))


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    timings = json.loads(Path(args[0]).read_text())
    frames_dir, f0, f1 = Path(args[1]), int(args[2]), int(args[3])
    preview = '--preview' in args
    scene = _setup_world(bpy.context.scene, timings, preview)
    animate_scene(scene, timings, preview)
    ext = 'jpg' if scene.render.image_settings.file_format == 'JPEG' else 'png'
    for f in range(f0, f1 + 1):
        if preview and f % 2 == 0:
            continue
        scene.frame_set(f)
        scene.render.filepath = str(frames_dir / f'frame_{f:04d}.{ext}')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
