"""Workshop environment, lighting, and material palette for the mechanical slot machine."""
from math import cos, sin, tau
import bpy
from mathutils import Vector
from engine.mesh import Batch, group, solid
from engine.materials import M, material
from product_settings import configure_fast_eevee


def _make_materials():
    material('jade', (0.018, 0.245, 0.175), rough=0.22, metal=0.18)
    material('nickel', (0.76, 0.80, 0.84), rough=0.14, metal=0.92)
    material('bakelite', (0.018, 0.018, 0.022), rough=0.16, metal=0.04)
    material('cream', (0.93, 0.88, 0.76), rough=0.44, metal=0.02)
    material('crimson', (0.78, 0.042, 0.024), rough=0.28, metal=0.05)
    material('gold_sym', (0.88, 0.46, 0.04), rough=0.20, metal=0.86)
    material('lemon_sym', (0.76, 0.94, 0.04), rough=0.36, metal=0.0)
    material('blued_steel', (0.065, 0.125, 0.22), rough=0.26, metal=0.82)
    material('satin_steel', (0.56, 0.60, 0.64), rough=0.30, metal=0.86)
    material('brass', (0.86, 0.56, 0.14), rough=0.26, metal=0.84)
    material('chrome', (0.84, 0.88, 0.92), rough=0.10, metal=0.96)
    material('spring_dark', (0.045, 0.052, 0.062), rough=0.38, metal=0.68)
    material('pale_backing', (0.86, 0.82, 0.73), rough=0.62, metal=0.02)
    material('coin_silver', (0.82, 0.84, 0.86), rough=0.16, metal=0.94)
    material('walnut', (0.14, 0.068, 0.028), rough=0.48, metal=0.0, grain=2.8)
    material('felt', (0.032, 0.165, 0.088), rough=0.86, metal=0.0, grain=6.0)
    material('wall_dark', (0.065, 0.072, 0.082), rough=0.72, metal=0.0)
    material('amber_lamp', (1.0, 0.72, 0.34), rough=0.2, metal=0.0, emit=3.5)
    material('hole_glow', (0.82, 0.94, 1.0), rough=0.2, metal=0.0, emit=2.8)
    material('ref_mark', (0.95, 0.28, 0.12), rough=0.35, metal=0.0, emit=0.6)


def _add_area_light(scene, name, loc, target, energy, color, sx, sy):
    data = bpy.data.lights.new(name, 'AREA')
    data.shape = 'RECTANGLE'
    data.energy = energy
    data.color = color
    data.size = sx
    data.size_y = sy
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return obj


def setup_studio(preview):
    """Create EEVEE scene, lighting, and casino repair bench environment."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    s.render.fps = 30
    configure_fast_eevee(s, preview)
    s.render.use_motion_blur = False
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.view_settings.exposure = 0.25

    s.world = bpy.data.worlds.new('RepairShop')
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (0.075, 0.085, 0.105, 1.0)
    bg.inputs[1].default_value = 0.85

    s.camera = bpy.data.objects.new('MainCam', bpy.data.cameras.new('MainCam'))
    s.camera.data.clip_start = 0.05
    s.camera.data.clip_end = 100.0
    s.collection.objects.link(s.camera)

    _make_materials()

    # Warm overhead practical, cool rim across disc edges, front fill, narrow backlight
    _add_area_light(s, 'KeyOverhead', (-1.8, -2.6, 3.2), (0.0, 0.0, 0.35), 260, (1.0, 0.88, 0.72), 2.2, 2.2)
    _add_area_light(s, 'RimCool', (2.6, 1.8, 1.6), (0.0, 0.1, 0.35), 180, (0.68, 0.86, 1.0), 1.4, 2.0)
    _add_area_light(s, 'FrontFill', (0.2, -3.4, 0.5), (0.0, 0.0, 0.32), 95, (0.94, 0.96, 1.0), 2.4, 1.6)
    _add_area_light(s, 'DiscBacklight', (0.0, 1.35, 0.42), (0.0, 0.18, 0.35), 85, (0.88, 0.95, 1.0), 0.9, 0.45)

    bench = group('RepairBench')
    solid('WalnutBench', (0.0, 0.0, -0.06), (8.0, 6.0, 0.12), 'walnut', bench, bevel=0.015)
    solid('GreenFeltMat', (0.0, -0.08, 0.004), (2.4, 1.7, 0.008), 'felt', bench, bevel=0.003)
    solid('BackWall', (0.0, 2.4, 1.8), (12.0, 0.2, 7.0), 'wall_dark', bench)
    solid('BackShelf', (0.0, 1.95, 1.35), (6.4, 0.45, 0.06), 'walnut', bench, bevel=0.008)

    # Defocused workshop props on back shelf & left bench edge
    b = Batch()
    b.rod((-1.35, 0.45, 0.008), (-1.35, 0.45, 0.22), 0.095, 'brass', 18)
    b.rod((-1.35, 0.45, 0.22), (-1.35, 0.45, 0.36), 0.018, 'brass', 10, r2=0.006)
    for sx in (-1.45, 1.45):
        b.rod((sx, 1.85, 1.38), (sx, 1.85, 1.62), 0.12, 'jade', 16)
        b.rod((sx, 1.85, 1.62), (sx, 1.85, 1.72), 0.14, 'amber_lamp', 16)
    b.make('WorkshopProps', bench)
    return s
