"""Toroidal diagrid dome, terraced Forest Valley, concourse, and Skytrain viaduct."""
import math
import bmesh
import bpy
from jewel_art import assign_mat, ensure_group


def _ring_dome_mesh(name, r_outer, r_oculus, z_rim, z_peak, z_oculus, half_only=False):
    bm = bmesh.new()
    u_steps = 36
    v_steps = 12
    u_max = math.pi if half_only else 2.0 * math.pi
    grid = []
    for i in range(u_steps + 1):
        u = (i / u_steps) * u_max
        row = []
        for j in range(v_steps + 1):
            t = j / v_steps
            r = r_oculus + (r_outer - r_oculus) * t
            # Inward-sloped toroidal profile: dips to central oculus, arches smoothly over atrium
            arch = math.sin(t * math.pi) * (z_peak - z_rim)
            z = z_oculus + (z_rim - z_oculus) * (t ** 0.72) + arch
            x = r * math.cos(u)
            y = r * math.sin(u)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for i in range(u_steps):
        for j in range(v_steps):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def build_dome(mats, parent):
    dome_grp = ensure_group('DomeGroup', parent)

    full_mesh = _ring_dome_mesh('DomeGlassFullMesh', 42.0, 4.2, 0.2, 32.0, 25.5, half_only=False)
    glass_full = bpy.data.objects.new('DomeGlassFull', full_mesh)
    bpy.context.scene.collection.objects.link(glass_full)
    assign_mat(glass_full, mats['glass_dome'])
    glass_full.parent = dome_grp

    wire_full = bpy.data.objects.new('DomeDiagridFull', full_mesh.copy())
    bpy.context.scene.collection.objects.link(wire_full)
    assign_mat(wire_full, mats['steel'])
    mod = wire_full.modifiers.new('Wire', 'WIREFRAME')
    mod.thickness = 0.24
    mod.use_replace = True
    wire_full.parent = dome_grp

    half_mesh = _ring_dome_mesh('DomeGlassHalfMesh', 42.0, 4.2, 0.2, 32.0, 25.5, half_only=True)
    glass_half = bpy.data.objects.new('DomeGlassHalf', half_mesh)
    bpy.context.scene.collection.objects.link(glass_half)
    assign_mat(glass_half, mats['glass_dome'])
    glass_half.parent = dome_grp

    wire_half = bpy.data.objects.new('DomeDiagridHalf', half_mesh.copy())
    bpy.context.scene.collection.objects.link(wire_half)
    assign_mat(wire_half, mats['steel'])
    mod_h = wire_half.modifiers.new('Wire', 'WIREFRAME')
    mod_h.thickness = 0.24
    mod_h.use_replace = True
    wire_half.parent = dome_grp

    # Perimeter base ring wall
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=42.2, depth=16.5, location=(0, 0, 8.25))
    shell = bpy.context.active_object
    shell.name = 'TerminalWall'
    assign_mat(shell, mats['concrete'])
    shell.parent = dome_grp
    shell.hide_render = True
    shell.hide_viewport = True

    return {
        'group': dome_grp,
        'full': [glass_full, wire_full],
        'half': [glass_half, wire_half],
    }


def _terrace_ring(name, r_in, r_out, z_bot, z_top, half_only=False):
    bm = bmesh.new()
    segs = 32
    u_max = math.pi if half_only else 2.0 * math.pi
    for i in range(segs):
        u0 = (i / segs) * u_max
        u1 = ((i + 1) / segs) * u_max
        v0 = bm.verts.new((r_in * math.cos(u0), r_in * math.sin(u0), z_bot))
        v1 = bm.verts.new((r_out * math.cos(u0), r_out * math.sin(u0), z_bot))
        v2 = bm.verts.new((r_out * math.cos(u1), r_out * math.sin(u1), z_bot))
        v3 = bm.verts.new((r_in * math.cos(u1), r_in * math.sin(u1), z_bot))
        v4 = bm.verts.new((r_in * math.cos(u0), r_in * math.sin(u0), z_top))
        v5 = bm.verts.new((r_out * math.cos(u0), r_out * math.sin(u0), z_top))
        v6 = bm.verts.new((r_out * math.cos(u1), r_out * math.sin(u1), z_top))
        v7 = bm.verts.new((r_in * math.cos(u1), r_in * math.sin(u1), z_top))
        bm.faces.new((v4, v5, v6, v7))
        bm.faces.new((v0, v3, v2, v1))
        bm.faces.new((v0, v1, v5, v4))
        bm.faces.new((v2, v3, v7, v6))
        if half_only and i == 0:
            bm.faces.new((v0, v4, v7, v3))
        if half_only and i == segs - 1:
            bm.faces.new((v1, v2, v6, v5))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_terraces_and_concourse(mats, parent):
    grp = ensure_group('TerracesGroup', parent)
    full_objs = []
    half_objs = []

    # 5 terraced garden levels + concourse slab (leave 4.5m glazed gap inside dome for exterior shots)
    levels = [
        (8.5, 42.0, -0.6, 0.0, 'concrete'),
        (14.5, 37.5, 0.0, 3.2, 'terrace'),
        (19.0, 37.5, 3.2, 6.4, 'terrace'),
        (23.5, 37.5, 6.4, 9.6, 'terrace'),
        (28.0, 37.5, 9.6, 12.8, 'terrace'),
    ]
    for idx, (r_in, r_out, z0, z1, mkey) in enumerate(levels):
        obj_f = _terrace_ring(f'TerraceFull_{idx}', r_in, r_out, z0, z1, half_only=False)
        assign_mat(obj_f, mats[mkey])
        obj_f.parent = grp
        full_objs.append(obj_f)

        obj_h = _terrace_ring(f'TerraceHalf_{idx}', r_in, r_out, z0, z1, half_only=True)
        assign_mat(obj_h, mats[mkey])
        obj_h.parent = grp
        half_objs.append(obj_h)

        # Foliage clusters on terraces 1..4 (keep front-center sightline clear)
        if idx >= 1:
            count = 14 + idx * 3
            for k in range(count):
                ang = (k / count) * 2.0 * math.pi
                rad = r_in + 2.2 + (k % 3) * 1.1
                fx, fy = rad * math.cos(ang), rad * math.sin(ang)
                if fy < -10.0 and abs(fx) < 16.0:
                    continue
                rad_main = 1.05 + (k % 3) * 0.28
                bpy.ops.mesh.primitive_ico_sphere_add(
                    subdivisions=2,
                    radius=rad_main,
                    location=(fx, fy, z1 + 0.7),
                )
                bush = bpy.context.active_object
                bush.name = f'Foliage_{idx}_{k}'
                bush.scale = (1.15, 1.15, 0.72)
                assign_mat(bush, mats['foliage_a'] if k % 2 == 0 else mats['foliage_b'])
                bush.parent = grp
                if math.sin(ang) < -0.05:
                    full_objs.append(bush)

    # Basement floor & walls (cutaway only on front half)
    base_h = _terrace_ring('BasementCutWall', 10.5, 42.0, -11.0, -0.6, half_only=True)
    assign_mat(base_h, mats['concrete_dark'])
    base_h.parent = grp
    half_objs.append(base_h)

    subfloor_f = _terrace_ring('BasementSubfloorFull', 0.1, 42.0, -12.2, -11.0, half_only=False)
    assign_mat(subfloor_f, mats['concrete_dark'])
    subfloor_f.parent = grp
    full_objs.append(subfloor_f)

    subfloor_h = _terrace_ring('BasementSubfloorHalf', 0.1, 42.0, -12.2, -11.0, half_only=True)
    assign_mat(subfloor_h, mats['concrete_dark'])
    subfloor_h.parent = grp
    half_objs.append(subfloor_h)

    # Exterior ground plaza apron (visible in full-dome Shots 2 & 10)
    plaza = _terrace_ring('ExteriorPlaza', 41.8, 95.0, -0.8, -0.05, half_only=False)
    assign_mat(plaza, mats['concrete_dark'])
    plaza.parent = grp
    full_objs.append(plaza)

    return {'group': grp, 'full': full_objs, 'half': half_objs}


def build_skytrain(mats, parent):
    grp = ensure_group('SkytrainGroup', parent)

    # Elevated viaduct beam passing through the atrium at Y = 11.5, Z = 12.6
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 11.5, 12.6))
    beam = bpy.context.active_object
    beam.name = 'SkytrainViaduct'
    beam.scale = (92.0, 3.2, 1.3)
    assign_mat(beam, mats['concrete'])
    beam.parent = grp

    # Support piers outside the inner waterfall zone
    for px in (-24.0, 24.0):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.95, depth=13.0, location=(px, 11.5, 6.1))
        pier = bpy.context.active_object
        pier.name = f'ViaductPier_{int(px)}'
        assign_mat(pier, mats['concrete'])
        pier.parent = grp

    # Train root
    train = ensure_group('SkytrainCar', grp)
    train.location = (-36.0, 11.5, 13.95)
    for car_idx, offset in enumerate((-6.2, 0.0, 6.2)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(offset, 0.0, 0.0))
        body = bpy.context.active_object
        body.name = f'SkytrainBody_{car_idx}'
        body.scale = (5.8, 2.3, 1.9)
        assign_mat(body, mats['train_body'])
        body.parent = train

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(offset, -1.16, 0.15))
        win = bpy.context.active_object
        win.name = f'SkytrainWindow_{car_idx}'
        win.scale = (4.8, 0.08, 0.75)
        assign_mat(win, mats['train_glass'])
        win.parent = train

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(offset, -1.17, -0.42))
        stripe = bpy.context.active_object
        stripe.name = f'SkytrainStripe_{car_idx}'
        stripe.scale = (5.6, 0.08, 0.24)
        assign_mat(stripe, mats['train_stripe'])
        stripe.parent = train

    return {'group': grp, 'train': train, 'beam': beam}
