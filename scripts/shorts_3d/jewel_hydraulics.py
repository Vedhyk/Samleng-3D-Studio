"""Rain Vortex hydraulics: oculus, waterfall column, acrylic funnel, basement tank, pumps, risers, flood & airflow."""
import math
import bmesh
import bpy
from jewel_art import assign_mat, ensure_group


def _open_cylinder(name, r_bot, r_top, z_bot, z_top, segs=32, rings=8):
    bm = bmesh.new()
    grid = []
    for j in range(rings + 1):
        t = j / rings
        r = r_bot + (r_top - r_bot) * t
        z = z_bot + (z_top - z_bot) * t
        row = []
        for i in range(segs):
            ang = (i / segs) * 2.0 * math.pi
            row.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        grid.append(row)
    for j in range(rings):
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((grid[j][i], grid[j][ni], grid[j + 1][ni], grid[j + 1][i]))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_hydraulics(mats, parent):
    grp = ensure_group('HydraulicsGroup', parent)

    # 1. Oculus steel weir & aeration nozzle ring at Z=25.5
    bpy.ops.mesh.primitive_torus_add(major_radius=4.35, minor_radius=0.45, location=(0, 0, 25.5))
    oculus_rim = bpy.context.active_object
    oculus_rim.name = 'OculusRim'
    assign_mat(oculus_rim, mats['aluminum'])
    oculus_rim.parent = grp

    nozzles = []
    for k in range(16):
        ang = (k / 16) * 2.0 * math.pi
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=10, radius=0.14, depth=0.6,
            location=(3.95 * math.cos(ang), 3.95 * math.sin(ang), 25.25),
        )
        noz = bpy.context.active_object
        noz.name = f'AerationNozzle_{k}'
        noz.rotation_euler = (0.0, math.radians(28), ang)
        assign_mat(noz, mats['aluminum'])
        noz.parent = grp
        nozzles.append(noz)

    # 2. 40m Waterfall Column (inner core + outer aerated mist + falling pulse rings)
    wf_core = _open_cylinder('WaterfallCore', 2.4, 3.85, -5.2, 25.3, segs=36, rings=12)
    assign_mat(wf_core, mats['water_core'])
    for p in wf_core.data.polygons:
        p.use_smooth = True
    wf_core.parent = grp

    wf_mist = _open_cylinder('WaterfallMist', 3.1, 4.10, -4.8, 25.3, segs=36, rings=12)
    assign_mat(wf_mist, mats['water_mist'])
    for p in wf_mist.data.polygons:
        p.use_smooth = True
    wf_mist.parent = grp

    wf_rings = []
    for idx in range(7):
        bpy.ops.mesh.primitive_torus_add(major_radius=3.15, minor_radius=0.18, location=(0, 0, -4.0 + idx * 4.2))
        ring = bpy.context.active_object
        ring.name = f'WaterfallRing_{idx}'
        assign_mat(ring, mats['water_mist'])
        ring.parent = grp
        wf_rings.append(ring)

    # 3. Lower Acrylic Funnel & Baffle Cylinder (Z = -5.5 to +2.8)
    funnel = _open_cylinder('AcrylicFunnel', 3.3, 8.4, -5.5, 2.8, segs=40, rings=6)
    assign_mat(funnel, mats['acrylic'])
    for p in funnel.data.polygons:
        p.use_smooth = True
    funnel.parent = grp

    bpy.ops.mesh.primitive_torus_add(major_radius=8.4, minor_radius=0.28, location=(0, 0, 2.8))
    funnel_lip = bpy.context.active_object
    funnel_lip.name = 'FunnelLip'
    assign_mat(funnel_lip, mats['aluminum'])
    funnel_lip.parent = grp

    # 4. Basement Retention Tank & Water Volume (Z = -10.8 to -5.5)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=10.2, depth=4.6, location=(0, 0, -8.3))
    tank_body = bpy.context.active_object
    tank_body.name = 'BasementTankPool'
    assign_mat(tank_body, mats['water_pool'])
    for p in tank_body.data.polygons:
        p.use_smooth = True
    tank_body.parent = grp

    # 5. Twin Basement Pumps & Hidden Riser Pipes (to oculus) + Overflow Pipe
    pumps = []
    riser_pulses = []
    for side, sx in (('L', -12.5), ('R', 12.5)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=1.25, depth=2.6, location=(sx, 0.0, -9.2))
        p_body = bpy.context.active_object
        p_body.name = f'BasementPump_{side}'
        p_body.rotation_euler = (0.0, math.radians(90), 0.0)
        assign_mat(p_body, mats['pump_body'])
        p_body.parent = grp
        pumps.append(p_body)

        # Vertical riser pipe inside structural zone up to Z=25.5
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.55, depth=35.2, location=(sx, 2.5, 8.4))
        riser = bpy.context.active_object
        riser.name = f'RiserPipe_{side}'
        assign_mat(riser, mats['pipe_supply'])
        riser.parent = grp

        # Top horizontal header from riser to oculus
        hx = sx * 0.52
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.45, depth=abs(sx) - 3.6, location=(hx, 1.25, 25.5))
        hdr = bpy.context.active_object
        hdr.name = f'OculusHeader_{side}'
        hdr.rotation_euler = (0.0, math.radians(90), math.radians(-11 if sx > 0 else 11))
        assign_mat(hdr, mats['pipe_supply'])
        hdr.parent = grp

        # Animated flow pulse spheres climbing the riser
        for p_idx in range(4):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.95, location=(sx, 2.5, -8.0 + p_idx * 8.5))
            pulse = bpy.context.active_object
            pulse.name = f'RiserPulse_{side}_{p_idx}'
            assign_mat(pulse, mats['pulse_glow'])
            pulse.parent = grp
            riser_pulses.append((pulse, p_idx))

    # Overflow drain pipe to airport cooling/irrigation
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.62, depth=14.0, location=(17.0, 0.0, -7.2))
    ovf = bpy.context.active_object
    ovf.name = 'OverflowDrain'
    ovf.rotation_euler = (0.0, math.radians(90), 0.0)
    assign_mat(ovf, mats['pipe_overflow'])
    ovf.parent = grp

    return {
        'group': grp,
        'oculus_rim': oculus_rim,
        'wf_core': wf_core,
        'wf_mist': wf_mist,
        'wf_rings': wf_rings,
        'funnel': funnel,
        'funnel_lip': funnel_lip,
        'tank_body': tank_body,
        'pumps': pumps,
        'riser_pulses': riser_pulses,
    }


def build_effects_and_props(mats, parent):
    grp = ensure_group('EffectsGroup', parent)

    # Hypothetical "What If?" flat flood floor & rising puddle (Shot 3)
    flood_grp = ensure_group('FloodTestGroup', grp)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=14.0, depth=0.4, location=(0, 0, -0.2))
    flat_floor = bpy.context.active_object
    flat_floor.name = 'HypotheticalFloor'
    assign_mat(flat_floor, mats['concrete'])
    flat_floor.parent = flood_grp

    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=11.5, depth=0.22, location=(0, 0, 0.05))
    flood_puddle = bpy.context.active_object
    flood_puddle.name = 'FloodPuddle'
    assign_mat(flood_puddle, mats['flood_water'])
    flood_puddle.parent = flood_grp

    # Scale traveler figures on the concourse (stay dry in real design, soaked in What If)
    people = []
    for idx, (px, py) in enumerate(((-7.5, -4.5), (-8.6, -5.2), (7.5, -4.2), (8.8, -5.5))):
        person = ensure_group(f'Traveler_{idx}', grp)
        person.location = (px, py, 0.0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.22, depth=1.05, location=(0, 0, 0.55))
        torso = bpy.context.active_object
        torso.name = f'TravelerTorso_{idx}'
        assign_mat(torso, mats['person_shirt'] if idx % 2 == 0 else mats['person_dark'])
        torso.parent = person

        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.19, location=(0, 0, 1.25))
        head = bpy.context.active_object
        head.name = f'TravelerHead_{idx}'
        assign_mat(head, mats['terrace'])
        head.parent = person
        people.append(person)

    # Tropical Rain Streaks above the dome (Shots 2 & 9)
    rain_grp = ensure_group('RainGroup', grp)
    rain_drops = []
    for k in range(56):
        ang = (k / 56) * 2.0 * math.pi
        rad = 5.0 + (k % 6) * 5.8
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=6, radius=0.045, depth=2.8,
            location=(rad * math.cos(ang), rad * math.sin(ang), 34.0 + (k % 5) * 3.2),
        )
        drop = bpy.context.active_object
        drop.name = f'RainDrop_{k}'
        drop.rotation_euler = (0.0, 0.14, 0.0)
        assign_mat(drop, mats['rain_streak'])
        drop.parent = rain_grp
        rain_drops.append((drop, rad * math.cos(ang), rad * math.sin(ang), k))

    # Evaporative Cooling Airflow Ribbons (Shot 8)
    air_grp = ensure_group('AirflowGroup', grp)
    air_puffs = []
    for side in (-1, 1):
        for idx in range(5):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.65, location=(side * 8.0, -2.0, 22.0))
            puff = bpy.context.active_object
            puff.name = f'AirPuff_{side}_{idx}'
            assign_mat(puff, mats['air_cool'])
            puff.parent = air_grp
            air_puffs.append((puff, side, idx))

    return {
        'group': grp,
        'flood_grp': flood_grp,
        'flood_puddle': flood_puddle,
        'people': people,
        'rain_grp': rain_grp,
        'rain_drops': rain_drops,
        'air_grp': air_grp,
        'air_puffs': air_puffs,
    }
