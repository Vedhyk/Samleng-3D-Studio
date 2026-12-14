"""55-second (1650-frame) Backyard Underground Bunker cutaway with 3 visual 3D failures."""
import math
import random
import sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_world import box, cyl, keys, move, show, grow, beam, light, shoot, world
from pool_materials import make_pbr_mat, hex_rgba


def make_bunker_mats(M):
    M['membrane'] = make_pbr_mat('membrane', None, '#161A20', roughness=0.45)
    M['crack_red'] = make_pbr_mat('crack_red', None, '#FF3B1F', emission=3.5, roughness=0.3)
    M['i_beam'] = make_pbr_mat('i_beam', None, '#4A5564', metallic=0.88, roughness=0.30)
    M['hatch'] = make_pbr_mat('hatch', None, '#2A333E', metallic=0.82, roughness=0.35)
    M['bed_fabric'] = make_pbr_mat('bed_fabric', None, '#D9CFC1', roughness=0.82)
    M['crate'] = make_pbr_mat('crate', None, '#7D6849', roughness=0.72)
    M['screen'] = make_pbr_mat('screen', None, '#1BF4FF', emission=0.0, roughness=0.15)
    bs_scr = M['screen'].node_tree.nodes.get('Principled BSDF')
    bs_scr.inputs['Emission Color'].default_value = hex_rgba('#1BF4FF')
    keys(bs_scr.inputs['Emission Strength'], 'default_value', (1, 0.0), (1380, 0.0), (1460, 4.5))

    # Ultra-clear architectural cutaway glass (92% Transparent + 8% Glossy)
    glass = bpy.data.materials.new('bunker_glass')
    glass.use_nodes = True
    gnt = glass.node_tree
    gnt.nodes.clear()
    g_out = gnt.nodes.new('ShaderNodeOutputMaterial')
    g_mix = gnt.nodes.new('ShaderNodeMixShader')
    g_mix.inputs['Fac'].default_value = 0.08
    g_tr = gnt.nodes.new('ShaderNodeBsdfTransparent')
    g_tr.inputs['Color'].default_value = hex_rgba('#F4FCFF')
    g_gl = gnt.nodes.new('ShaderNodeBsdfGlossy')
    g_gl.inputs['Color'].default_value = hex_rgba('#DDF6FF')
    g_gl.inputs['Roughness'].default_value = 0.04
    gnt.links.new(g_tr.outputs[0], g_mix.inputs[1])
    gnt.links.new(g_gl.outputs[0], g_mix.inputs[2])
    gnt.links.new(g_mix.outputs[0], g_out.inputs[0])
    M['bunker_glass'] = glass

    # Translucent toxic green CO2 fog for Visual Failure #3
    fog = bpy.data.materials.new('co2_fog')
    fog.use_nodes = True
    nt = fog.node_tree
    bs = nt.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = hex_rgba('#4CE03C')
    bs.inputs['Roughness'].default_value = 0.65
    bs.inputs['Emission Color'].default_value = hex_rgba('#3BD12E')
    bs.inputs['Emission Strength'].default_value = 0.55
    bs.inputs['Alpha'].default_value = 0.0
    keys(bs.inputs['Alpha'], 'default_value',
         (1, 0.0), (805, 0.0), (865, 0.48), (975, 0.48), (1055, 0.0))
    fog.blend_method = 'BLEND' if hasattr(fog, 'blend_method') else 'HASHED'
    M['co2_fog'] = fog


def build_air_circuit(M):
    """Orange intake snorkel + filter unit + blue exhaust pipe + glowing clean-air orbs."""
    intake = [(-1.38, 1.55, 0.42), (-1.38, 1.55, -0.35), (-1.38, 0.75, -0.35),
              (-1.38, 0.75, -1.18), (-0.52, 0.75, -1.18)]
    exhaust = [(0.52, 0.75, -1.18), (1.38, 0.75, -1.18), (1.38, 0.75, -0.35),
               (1.38, 1.55, -0.35), (1.38, 1.55, 0.42)]
    all_pts = [Vector(p) for p in intake] + [Vector(p) for p in exhaust]

    for segs, mat_key, f0 in [(intake, 'pipe_orange', 915), (exhaust, 'pipe_blue', 945)]:
        route = [Vector(p) for p in segs]
        for i, (a, b) in enumerate(zip(route, route[1:])):
            p = cyl('AirPipe', 0.055, (b - a).length + 0.02, (a + b) * 0.5, M[mat_key])
            p.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler()
            move(p, f0 + i * 7, f0 + 26 + i * 7, (0, 0, 1.6))
            j = cyl('AirJoint', 0.078, 0.11, a, M[mat_key], (90, 0, 0))
            move(j, f0 + i * 7, f0 + 26 + i * 7, (0, 0, 1.6))
        # Periscope snorkel cap above grass
        cap = cyl('SnorkelCap', 0.11, 0.08, (segs[0][0] if mat_key == 'pipe_orange' else segs[-1][0], 1.55, 0.46), M['hatch'])
        move(cap, f0 + 24, f0 + 48, (0, 0, 1.4))

    # Central HEPA air-scrubber box on rear bunker wall (slides cleanly from cutaway front)
    move(box('AirScrubber', (1.08, 0.28, 0.42), (0.0, 0.72, -1.18), M['pump'], 0.02), 935, 975, (0, -2.2, 0))
    for dx in (-0.28, 0.28):
        move(cyl('FanRing', 0.14, 0.04, (dx, 0.57, -1.18), M['aqua'], (90, 0, 0)), 945, 980, (0, -2.2, 0))

    # Glowing white clean-air orbs traveling down orange intake and out blue exhaust
    route = [Vector(p) for p in intake]
    lengths = [(b - a).length for a, b in zip(route, route[1:])]
    total_len = sum(lengths)
    for n in range(5):
        start = 985 + n * 48
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.072)
        orb = bpy.context.object
        orb.data.materials.append(M['flow_glow'])
        show(orb, start, start + 96)
        for i in range(96):
            d = total_len * i / 95.0
            for j, L in enumerate(lengths):
                if d <= L or j == len(lengths) - 1:
                    pt = route[j].lerp(route[j + 1], min(1.0, d / max(1e-4, L)))
                    keys(orb, 'location', (start + i, pt))
                    break
                d -= L


def build_bunker_scene(M, cam, target):
    make_bunker_mats(M)

    # 1. Layered earth strata & surrounding lawn banks (cutaway pit 3.6m x 2.4m x 2.3m deep)
    for z, h, m in [(-4.45, 3.6, 'soil'), (-2.55, 0.34, 'clay'), (-2.30, 0.16, 'soil')]:
        box('Stratum', (9.2, 4.4, h), (0, 0.35, z), M[m])
    for x, y, w, d in [(0, 2.15, 6.8, 1.9), (-2.6, 0, 1.6, 2.4), (2.6, 0, 1.6, 2.4)]:
        box('Bank', (w, d, 2.24), (x, y, -1.11), M['soil'])
        box('Grass', (w, d, 0.12), (x, y, 0.06), M['grass'])

    rng = random.Random(91)
    for _ in range(42):
        cyl('Stone', rng.uniform(0.025, 0.095), 0.07,
            (rng.uniform(-3.1, 3.1), -1.78, rng.uniform(-2.68, -2.42)), M['bedrock'], (90, 0, 0))

    # 2. VISUAL FAILURE #1 (f1..220): Plain unsealed concrete box floods with brown groundwater!
    naive_floor = box('NaiveFloor', (3.3, 2.25, 0.18), (0, -0.02, -2.12), M['concrete'])
    naive_back = box('NaiveBack', (3.3, 0.16, 1.72), (0, 1.02, -1.22), M['concrete'])
    for obj in (naive_floor, naive_back):
        show(obj, 1, 225)
    flood = box('FloodWater', (3.18, 2.15, 0.95), (0, -0.02, -1.62), M['mud_water'], 0.02)
    show(flood, 1, 225)
    keys(flood, 'scale', (1, (1, 1, 0.03)), (75, (1, 1, 0.95)), (175, (1, 1, 0.95)), (220, (1, 1, 0.02)))
    keys(flood, 'location', (1, (0, -0.02, -2.02)), (75, (0, -0.02, -1.56)), (175, (0, -0.02, -1.56)), (220, (0, -0.02, -2.02)))

    # 3. FIX #1 (f225..405): Crushed gravel drainage bed + black waterproof membrane
    grow(box('GravelBed', (3.55, 2.38, 0.28), (0, 0, -2.08), M['gravel']), 225, 295)
    for i, (x, y, z, w, d, h) in enumerate([
        (0, -0.02, -1.91, 3.48, 2.32, 0.06),
        (0, 1.11, -1.10, 3.48, 0.06, 1.66),
        (-1.71, -0.02, -1.10, 0.06, 2.32, 1.66),
        (1.71, -0.02, -1.10, 0.06, 2.32, 1.66),
    ]):
        grow(box('Membrane', (w, d, h), (x, y, z), M['membrane']), 295 + i * 16, 345 + i * 16, 0 if i < 2 else 2)

    # 4. VISUAL FAILURE #2 (f405..575): Thin flat roof + soil load -> roof SAGS & CRACKS RED!
    weak_roof = box('WeakRoof', (3.36, 2.26, 0.14), (0, -0.02, -0.32), M['concrete'])
    show(weak_roof, 405, 580)
    keys(weak_roof, 'location', (405, (0, -0.02, -0.32)), (465, (0, -0.02, -0.32)), (520, (0, -0.02, -0.56)))
    keys(weak_roof, 'rotation_euler', (405, (0, 0, 0)), (465, (0, 0, 0)), (520, (0.06, 0.07, 0)))

    soil_load = box('HeavySoilLoad', (3.44, 2.30, 0.38), (0, -0.02, -0.05), M['soil'])
    move(soil_load, 430, 475, (0, 0, 2.4))
    show(soil_load, 430, 580)
    keys(soil_load, 'location', (475, (0, -0.02, -0.05)), (520, (0, -0.02, -0.28)))

    # Bold glowing red fracture lines across the front face of the buckling roof
    for i, (x, rz, length) in enumerate([(-0.75, 0.42, 0.95), (0.0, -0.32, 1.35), (0.78, 0.38, 0.92)]):
        crack = box('StressCrack', (length, 0.07, 0.075), (x, -1.17, -0.53), M['crack_red'])
        crack.rotation_euler = (0, rz, 0)
        show(crack, 486 + i * 6, 580)

    # 5. FIX #2 (f585..805): Heavy steel I-beam ribs + rebar grid + thick reinforced concrete vault
    grow(box('VaultFloor', (3.34, 2.20, 0.24), (0, -0.02, -1.76), M['concrete']), 585, 625)
    for j, (x, y, w, d) in enumerate([(0, 0.98, 3.34, 0.20), (-1.57, -0.08, 0.20, 2.12), (1.57, -0.08, 0.20, 2.12)]):
        grow(box('VaultWall', (w, d, 1.48), (x, y, -0.92), M['concrete']), 615 + j * 14, 665 + j * 14)

    for i in range(6):
        x = -1.30 + i * 0.52
        move(box('SteelIBeam', (0.09, 2.16, 0.18), (x, -0.04, -0.26), M['i_beam'], 0.008), 665 + i * 9, 705 + i * 9, (0, 0, 2.5))
    for i in range(5):
        y = -0.92 + i * 0.45
        move(cyl('VaultRebar', 0.024, 3.24, (0, y, -0.15), M['steel'], (0, 90, 0)), 710 + i * 7, 745 + i * 7, (0, 0, 2.2))

    # Thick reinforced concrete roof slab + permanent earth cover
    grow(box('VaultRoof', (3.42, 2.28, 0.24), (0, -0.02, -0.07), M['concrete']), 745, 795)

    # 6. VISUAL FAILURE #3 (f805..1055): Sealed hatch -> green CO2 fog builds up -> air-scrubber clears it!
    hatch = box('BlastHatch', (0.86, 0.86, 0.09), (-0.92, 0.25, 0.09), M['hatch'], 0.015)
    move(hatch, 795, 830, (0, 0, 1.8))
    fog_box = box('CO2Volume', (2.92, 1.92, 1.32), (0, -0.04, -0.98), M['co2_fog'])
    show(fog_box, 805, 1060)

    build_air_circuit(M)

    # 7. ARCHITECTURAL INTERIOR + CUTAWAY GLASS + CAMOUFLAGE TURF (f1065..1380)
    for i in range(8):
        grow(box('BunkerFloor', (2.92, 0.23, 0.06), (0, -0.88 + i * 0.24, -1.61), M['wood'], 0.004),
             1065 + i * 5, 1095 + i * 5, 0)
    # Twin bunk beds on left side
    for z in (-1.34, -0.78):
        move(box('BunkFrame', (0.98, 0.62, 0.07), (-0.92, 0.48, z), M['wood'], 0.01), 1105, 1145, (-2.0, 0, 0))
        move(box('Mattress', (0.90, 0.56, 0.11), (-0.92, 0.48, z + 0.08), M['bed_fabric'], 0.025), 1112, 1152, (-2.0, 0, 0))
    for dx in (-1.38, -0.46):
        move(box('BunkPost', (0.06, 0.06, 1.18), (dx, 0.18, -1.00), M['i_beam']), 1100, 1138, (0, -2.0, 0))

    # Storage shelves + supply crates + glowing wall monitor on right side
    for z in (-1.28, -0.92, -0.58):
        move(box('Shelf', (0.86, 0.34, 0.04), (0.96, 0.66, z), M['wood']), 1135, 1175, (0, -2.0, 0))
        move(box('SupplyCrate', (0.30, 0.26, 0.22), (0.76, 0.66, z + 0.13), M['crate'], 0.015), 1145, 1185, (0, -2.0, 0))
        move(box('SupplyCrate', (0.28, 0.24, 0.20), (1.14, 0.66, z + 0.12), M['crate'], 0.015), 1152, 1192, (0, -2.0, 0))

    move(box('MonitorFrame', (0.64, 0.05, 0.38), (0.0, 0.84, -0.62), M['hatch'], 0.01), 1165, 1205, (0, -2.2, 0))
    move(box('MonitorScreen', (0.56, 0.04, 0.30), (0.0, 0.81, -0.62), M['screen']), 1170, 1210, (0, -2.2, 0))

    # Crystal-clear front cutaway glass + steel trim
    move(box('CutawayGlass', (3.08, 0.045, 1.52), (0, -1.16, -0.94), M['bunker_glass']), 1225, 1280, (0, 0, 4.6))
    move(box('GlassTrim', (3.08, 0.075, 0.03), (0, -1.16, -0.17), M['steel']), 1225, 1280, (0, 0, 4.6))

    # Topsoil + camouflage grass lid over bunker roof (seals 100% flush with lawn!)
    grow(box('CamoGrass', (3.66, 2.44, 0.14), (0, 0, 0.08), M['grass']), 1285, 1365, 0)

    # 8. GOLDEN HOUR INTERIOR LIGHTS (ignite smoothly f1350..1450)
    def bunker_light(name, xyz, color, energy):
        data = bpy.data.lights.new(name, 'POINT')
        data.color = color
        data.shadow_soft_size = 0.28
        data.specular_factor = 0
        keys(data, 'energy', (1, 0), (1090, 0), (1140, energy * 0.45), (1360, energy * 0.45), (1450, energy))
        obj = bpy.data.objects.new(name, data)
        obj.location = xyz
        bpy.context.scene.collection.objects.link(obj)

    for x in (-0.95, 0.95):
        bunker_light('BunkerWarm', (x, -0.15, -0.48), (1.0, 0.74, 0.38), 75)
        light('YardLantern', (x * 2.1, 2.25, 0.65), (1.0, 0.54, 0.20), 42)
    bunker_light('ConsoleGlow', (0.0, 0.35, -0.65), (0.12, 0.88, 1.0), 34)

    # Shift sun golden-hour keyframes to fit 1650-frame timeline (f1360..1500)
    scene = bpy.context.scene
    sun = next(o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN')
    sun.data.animation_data_clear()
    sun.animation_data_clear()
    keys(sun, 'rotation_euler', (1, (0.67, -0.45, -0.55)), (1350, (0.67, -0.45, -0.55)), (1500, (1.22, -0.44, -0.70)))
    keys(sun.data, 'color', (1, (1.0, 0.94, 0.82)), (1350, (1.0, 0.94, 0.82)), (1500, (1.0, 0.52, 0.24)))
    bg = scene.world.node_tree.nodes.get('Background').inputs['Strength']
    scene.world.node_tree.animation_data_clear()
    keys(bg, 'default_value', (1, 1.04), (1350, 1.04), (1500, 0.58))

    # Smooth 55-second hero camera choreography
    shoot(cam, target, [
        (1, (2.3, -6.9, 3.6), (0, 0, -0.95)),
        (180, (1.4, -6.1, 3.1), (0, 0, -1.15)),
        (360, (-2.1, -6.8, 3.9), (0, 0, -0.95)),
        (515, (0.4, -5.8, 2.2), (0, -0.3, -0.45)),
        (720, (2.4, -6.7, 3.4), (0, 0, -0.75)),
        (880, (0.0, -6.0, 1.4), (0, -0.2, -0.95)),
        (1040, (-1.8, -6.5, 2.6), (0, 0.2, -0.85)),
        (1240, (1.7, -6.5, 2.3), (0, -0.1, -0.85)),
        (1420, (-1.9, -6.8, 2.9), (0, 0.0, -0.70)),
        (1650, (2.8, -7.2, 3.8), (0, 0.1, -0.60)),
    ])


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    mode = args[1]

    scene, cam, target, M = world(0)
    scene.frame_end = 1650
    build_bunker_scene(M, cam, target)

    if mode == 'stills':
        marks = [80, 270, 520, 725, 895, 1020, 1195, 1340, 1580]
        for idx, frame in enumerate(marks, 1):
            scene.frame_set(frame)
            scene.render.filepath = str(out / f'still_{idx:02d}.png')
            bpy.ops.render.render(write_still=True)
    else:
        a, b = int(mode), int(args[2])
        for frame in range(a, b + 1):
            scene.frame_set(frame)
            scene.render.filepath = str(out / f'frame_{frame:04d}.png')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
