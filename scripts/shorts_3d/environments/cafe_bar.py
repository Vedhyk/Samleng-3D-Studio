"""Espresso Cafe Bar environment (dark walnut, slate brick, brass shelf, coffee props)."""


def build_espresso_cafe_bar(m):
    """Build a warm, dark-walnut cafe bar distinct from the home kitchen."""
    import bpy
    from mathutils import Vector
    from build_world import box, cyl
    from materials import build_principled_material
    from pool_materials import make_pbr_mat
    walnut = make_pbr_mat('cafe_walnut', 'wood', '#3E2518', scale=0.7, roughness=0.38)
    slate = make_pbr_mat('cafe_slate', None, '#1D2127', roughness=0.68)
    grout = make_pbr_mat('cafe_grout', None, '#121519', roughness=0.85)
    brass = build_principled_material('CafeBrass', 'machined_brass')
    glass = build_principled_material('CafeGlass', 'borosilicate_glass')
    beans = make_pbr_mat('cafe_beans', None, '#2A1810', roughness=0.55)
    steel = build_principled_material('CafeSteel', 'brushed_steel')

    # Dark walnut counter (top at z = 0.0) & charcoal slate brick wall
    box('CafeCounter', (16.0, 9.0, 0.2), (0.0, 0.0, -0.1), walnut, 0.018)
    box('CafeWall', (15.0, 0.15, 10.0), (0.0, 2.25, 2.0), grout)
    for j in range(9):
        for i in range(-6, 7):
            x = i * 0.96 + (j % 2) * 0.48
            box('SlateTile', (0.93, 0.055, 0.36), (x, 2.16, j * 0.38 + 0.19), slate, 0.01)

    # Floating walnut & brass cafe shelf above (z = 1.92)
    box('CafeShelf', (5.4, 0.65, 0.08), (0.0, 1.84, 1.92), walnut, 0.015)
    for sx in (-1.9, 1.9):
        box('ShelfBracket', (0.06, 0.52, 0.32), (sx, 1.90, 1.72), brass, 0.008)

    # Coffee props on counter (left bean canister + right stainless tamper & cup)
    cyl('BeanCanister', 0.20, 0.44, (-1.22, 0.35, 0.22), glass, (0, 0, 0))
    cyl('BeanFill', 0.17, 0.30, (-1.22, 0.35, 0.16), beans, (0, 0, 0))
    cyl('CanisterLid', 0.21, 0.045, (-1.22, 0.35, 0.45), brass, (0, 0, 0))

    cyl('TamperBase', 0.11, 0.04, (1.18, 0.18, 0.02), steel, (0, 0, 0))
    cyl('TamperHandle', 0.045, 0.18, (1.18, 0.18, 0.13), walnut, (0, 0, 0))

    # Warm cafe key + cool slate rim + overhead bar accent
    for loc, energy, size, color in [
        ((-2.8, -3.8, 4.4), 480, 3.6, (1.0, 0.86, 0.68)),
        ((3.0, -2.2, 2.0), 220, 2.8, (0.68, 0.82, 1.0)),
        ((0.0, 0.8, 3.2), 260, 2.0, (1.0, 0.92, 0.80)),
    ]:
        lamp = bpy.data.lights.new('CafeLight', 'AREA')
        lamp.energy, lamp.size, lamp.color = energy, size, color
        ob = bpy.data.objects.new('CafeLight', lamp)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (Vector((0.0, 0.0, 0.7)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
