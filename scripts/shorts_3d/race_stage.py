"""Twilight mountain observatory for the two-lane rolling race."""
from math import cos, pi, sin, tau
from random import Random

import bpy

from engine import finish
from engine.camera import lens
from engine.materials import M, material
from engine.mesh import Batch
from product_settings import configure_fast_eevee


def _sky(rng):
    # A vertical twilight gradient stays fixed in the landscape during camera moves.
    material('stage sky', (.008, .016, .046), emit=1)
    tree = M['stage sky'].node_tree
    coords = tree.nodes.new('ShaderNodeTexCoord')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    stops = ramp.color_ramp.elements
    stops[0].position = .30
    stops[0].color = (.14, .092, .16, 1)
    stops[1].position = .69
    stops[1].color = (.004, .009, .035, 1)
    stops.new(.41).color = (.053, .085, .17, 1)
    stops.new(.52).color = (.014, .031, .092, 1)
    ramp.color_ramp.interpolation = 'EASE'
    tree.links.new(coords.outputs['Generated'], split.inputs[0])
    tree.links.new(split.outputs['Z'], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], tree.nodes['Principled BSDF'].inputs['Emission Color'])
    sky = Batch()
    sky.poly([(-45, 36, -16), (45, 36, -16), (45, 36, 24), (-45, 36, 24)],
             [(0, 1, 2, 3)], 'stage sky')
    sky.make('Twilight')

    material('stage starlight', (.44, .63, .94), emit=1.45)
    stars = Batch()
    for _ in range(360):
        x, z = rng.uniform(-27, 27), rng.uniform(-2, 16)
        r = .013 + .027 * rng.random() ** 4
        stars.poly([(x + r*cos(i*pi/3), 33, z + r*sin(i*pi/3)) for i in range(6)],
                   [tuple(range(6))], 'stage starlight')
    stars.make('Winter stars')


def _mountains(rng):
    hills = Batch()
    for name, y, level, scale, color in [
        ('stage alpine', 22, 1.35, 1.65, (.036, .055, .108)),
        ('stage pass', 15, .64, 1.12, (.017, .033, .068)),
        ('stage foothills', 9, -.12, .65, (.007, .016, .036)),
    ]:
        material(name, color, rough=1, emit=.95)
        # Subdivide long slopes with progressively smaller rocky outcrops.
        ridge = [(i*3.5, level + scale*rng.uniform(-.7, 1)) for i in range(-9, 10)]
        for amplitude in (.54, .28, .13, .065, .03):
            points = [ridge[0]]
            for (x, z), (u, v) in zip(ridge, ridge[1:]):
                points.append(((x+u)/2, (z+v)/2 + amplitude*scale*rng.uniform(-1, 1)))
                points.append((u, v))
            ridge = points
        strip = [(x, y, h) for x, z in ridge for h in (-15, z)]
        hills.poly(strip, [(i, i+2, i+3, i+1) for i in range(0, len(strip)-2, 2)], name)
    hills.make('Three ridgelines')


def _observatory():
    material('stage basalt', (.008, .019, .041), emit=.68)
    material('stage zinc', (.044, .078, .135), rough=.42, metal=.42, emit=.44)
    material('stage amber', (1, .43, .12), emit=1.25)
    dome = Batch()
    x, y, z = 3.22, 10.8, 1.96
    dome.rod((x, y, -6), (x, y, z), .94, 'stage basalt', 64)
    for h, radius in ((z-.46, 1.04), (z-.06, 1.01)):
        dome.rod((x, y, h), (x, y, h+.065), radius, 'stage zinc', 64)
    rows = []
    for j in range(17):
        angle = j*(pi/2-.008)/16
        r = .96*cos(angle)
        rows.append([(x+r*cos(i*tau/64), y+r*sin(i*tau/64), z+.96*sin(angle))
                     for i in range(64)])
    dome.rings(rows, 'stage zinc')
    # The dark meridian slit and two raised shutter lips follow the dome.
    for dx, radius, key in ((0, .095, 'stage basalt'), (-.105, .019, 'stage zinc'),
                            (.105, .019, 'stage zinc')):
        path = [(x+dx, y-.965*cos(i*pi/32), z+.965*sin(i*pi/32)) for i in range(33)]
        for a, b in zip(path, path[1:]):
            dome.rod(a, b, radius, key)
    for i in (-5, -4, -1, 0, 1, 4):
        a = i*.225
        dome.box((x+.942*sin(a), y-.942*cos(a), z-.25), (.085, .025, .135),
                 'stage amber', (0, 0, a))
    for cx, h, width in [(-4.8, .87, 2.1), (-3.5, .63, 1.2), (4.64, 1.02, 1.4)]:
        dome.box((cx, y, h-3), (width, 1.2, 6), 'stage basalt')
        dome.box((cx, y, h), (width+.12, 1.32, .06), 'stage zinc')
        for offset in (-.34, -.22, .18, .30):
            dome.box((cx+offset*width, y-.61, h-.19), (.068, .03, .088), 'stage amber')
    dome.make('Summit observatory')


def _terrace():
    material('stage slate', (.012, .023, .047), rough=.56, metal=.18)
    finish.grain(M['stage slate'], (.46, .63), (4, 4, 4))
    material('stage bronze', (.16, .088, .039), rough=.43, metal=.72)
    deck = Batch()
    deck.box((0, -5, -.42), (32, 18, .44), 'stage slate')
    deck.box((0, 3.91, -.21), (32, .16, .084), 'stage zinc')
    deck.make('Slate terrace', bevel=.018)
    # Inlaid circles evoke the pavilion's azimuth scale.
    inlay = Batch()
    for radius, width in ((2.96, .012), (3.06, .024)):
        rows = []
        for i in range(193):
            a = tau*i/192
            rows.append([(r*cos(a), r*sin(a), h) for r, h in
                         ((radius, -.21), (radius, -.197),
                          (radius+width, -.197), (radius+width, -.21))])
        inlay.rings(rows, 'stage bronze', cap=False)
    inlay.make('Meridian inlay')


def setup_stage(preview):
    """Initialize an empty race scene before the caller adds lanes and animation."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M.clear()
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    configure_fast_eevee(scene, preview)
    scene.eevee.taa_render_samples = 2 if preview else 4
    scene.render.resolution_percentage = 100
    scene.render.use_motion_blur = False
    scene.render.fps = 30
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new('Blue hour')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.12, .18, .32, 1)
    bg.inputs['Strength'].default_value = .55
    camera = bpy.data.objects.new('Race camera', bpy.data.cameras.new('Portrait'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    lens(scene, (0, 0, 1.95), 0, .32, 5.4)
    target = (0, 0, 1.95)
    key = finish.softbox(scene, 'Key', (-3.6, -4, 7), target, (1, .87, .72), 830, (4, 3))
    key.data.use_shadow = True
    finish.softbox(scene, 'Fill', (4, -3, 4), target, (.60, .79, 1), 430, (3, 4))
    finish.softbox(scene, 'Rim', (0, 3.8, 5), target, (.48, .74, 1), 880, (5, .65))
    rng = Random(2718)
    _sky(rng)
    _mountains(rng)
    _observatory()
    _terrace()
    return scene
