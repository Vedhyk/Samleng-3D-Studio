"""Static alpine scenery for the photo finish stage, added after build_race.setup."""
from math import atan, cos, hypot, sin, tau
from random import Random

import bpy

from engine.materials import M, material
from engine.mesh import Batch


def _peaks(rng):
    # Broken snow lines and shaded rock ribs dissolve into the same low haze.
    # Bake the aerial perspective into vertex colours instead of using a volume.
    material('Valley air', (.04, .07, .14))
    tree = M['Valley air'].node_tree
    tint = tree.nodes.new('ShaderNodeVertexColor')
    tint.layer_name = 'Dusk'
    glow = tree.nodes.new('ShaderNodeEmission')
    tree.links.new(tint.outputs[0], glow.inputs[0])
    tree.links.new(glow.outputs[0], tree.nodes['Material Output'].inputs['Surface'])
    rock, colors = Batch(), []
    crest = [(-10, 1.1), (-6.7, 2.35), (-5.5, 1.34), (-4.9, 1.55),
             (-3.9, .92), (-2.65, 2.16), (-2.3, 1.85), (-1.86, 2.61),
             (-1.36, 1.98), (-.94, 1.83), (.26, .67), (1.56, 1.38),
             (2.8, .6), (5.4, 2.24), (6.1, 1.56), (7, 2.12), (11, .48)]
    for scale in (.19, .095, .045):
        ridge = [crest[0]]
        for (x, h), (u, k) in zip(crest, crest[1:]):
            ridge.extend([((x+u)/2, (h+k)/2 + rng.uniform(-scale, scale)), (u, k)])
        crest = ridge

    def rib(x, h):
        y = 14.46 + rng.uniform(-.28, .28)
        drop = .10 + max(0, h-1.25)*rng.uniform(.13, .55)
        return [(x, y, h), (x-.24*drop, y-.35*drop, h-drop),
                (x-.57, y-.86, .16), (x-.75, 12.2, -5)]

    left = rib(*crest[0])
    for x, h in crest[1:]:
        right = rib(x, h)
        lit = right[0][1] < left[0][1]
        stone = (.038, .060, .115) if lit else (.031, .053, .105)
        ice = (.175, .164, .23) if lit else (.077, .109, .19)
        snow = ice if h > rng.uniform(1.34, 1.78) else stone
        haze = (.044, .073, .136)
        for i, (top, bottom) in enumerate([(snow, snow), (stone, haze), (haze, stone)]):
            rock.poly([left[i+1], right[i+1], right[i], left[i]],
                      [(0, 1, 2), (0, 2, 3)], 'Valley air')
            colors.extend([(*bottom, 1)]*2 + [(*top, 1)]*2)
        left = right
    mesh = rock.make('Glacial cirques').data
    attr = mesh.color_attributes.new(name='Dusk', type='FLOAT_COLOR', domain='POINT')
    attr.data.foreach_set('color', [v for rgba in colors for v in rgba])


def _fir(b, rng, x, y, z, height, key):
    b.rod((x, y, z-.06), (x, y, z+.44*height), .024*height, key, 5)
    spread = height*rng.uniform(.145, .215)
    for layer in range(4):
        a = rng.random()*tau
        r = spread*(1-.205*layer)
        base = z + height*(.16+.17*layer)
        tips = []
        for j in range(12):
            angle = a + tau*j/12
            radius = r*rng.uniform(.84, 1.12)*(1 if j % 2 else .61)
            tips.append((x+radius*cos(angle), y+radius*sin(angle),
                         base + height*(.055*(1-j % 2) + rng.uniform(-.03, .03))))
        tips.append((x, y, base + height*(.46-.043*layer)))
        b.poly(tips, [(j, (j+1) % 12, 12) for j in range(12)], key)


def _chalet(b, rng, x, y, z, w):
    h, d = w*rng.uniform(.48, .82), w*.84
    eave, rise = z+h, w*rng.uniform(.34, .56)
    b.box((x, y, eave-h/2-.09), (w, d, h+.18), 'Chalet')
    b.rings([[(x-w/2, v, eave), (x+w/2, v, eave), (x, v, eave+rise)]
             for v in (y+d/2, y-d/2)], 'Chalet')
    for sign in (-1, 1):
        b.box((x+sign*.28*w, y, eave+.44*rise), (1.17*hypot(.5*w, rise), d*1.27, .07*w),
              'Frost slate', (0, sign*atan(2*rise/w), 0))
    b.box((x+.29*w, y+.12*w, eave+.5*rise), (.12*w, .15*w, rise), 'Chalet')
    for dx, dz in [(-.29, -.29), (0, -.29), (.29, -.29), (0, .14)]:
        if rng.random() < .78:
            b.box((x+dx*w, y-d/2, eave+dz*w), (.13*w, .012, .17*w),
                  rng.choice(['Hearth', 'Honey']))


def _woods(rng):
    for name, rgb, strength in [
        ('Far spruce', (.013, .031, .056), .82), ('Fir', (.005, .016, .029), .55),
        ('Near fir', (.003, .009, .018), .35), ('Chalet', (.027, .029, .052), .7),
        ('Frost slate', (.052, .086, .146), .6), ('Hearth', (.86, .32, .078), .82),
        ('Honey', (.59, .19, .052), .62),
    ]:
        material(name, rgb, rough=.95, emit=strength)
    forest, houses = Batch(), Batch()
    # Leave a pocket of dark forest behind the launch close-up.
    sites = ([-5.3, -4.55, -3.87, -3.24, -.96, -.38, .18, 1.32, 1.94, 4.6, 5.2],
             [-4.8, -4.09, -.64, .04, .71, 1.68, 2.28, 3.96, 4.65], [])
    for row, (y, level, key) in enumerate([(8.08, -.31, 'Far spruce'),
                                          (6.84, -.68, 'Fir'), (5.66, -1.12, 'Near fir')]):
        def ground(x):
            return level + .15*sin(2*x+row) + .07*cos(4*x) + .065*abs(x)

        bank = []
        for i in range(-64, 65):
            x = i*.125
            bank.extend([(x, y, -5), (x, y, ground(x)), (x, y+.92, ground(x))])
        forest.poly(bank, [(i, i+3, i+4, i+1) for i in range(len(bank)-3)
                           if i % 3 != 2], key)
        for i in range(-69, 70):
            x = i*.11 + rng.uniform(-.05, .05)
            if row and abs(x) < 2.85 and rng.random() < .62:
                continue
            height = rng.uniform(.22, .68) * (1+.45*row)
            if row == 2 and abs(x) < 2.65:
                height *= .48
            # Keep the canopy behind the roof overhangs, with taller groups between homes.
            near_house = any(abs(x-site) < .52 for site in sites[row])
            depth = rng.uniform(.79, .89) if near_house else rng.uniform(.02, .34)
            _fir(forest, rng, x, y+depth, ground(x)-.12, height, key)
        for x in sites[row]:
            _chalet(houses, rng, x, y+.31, ground(x)-.04, rng.uniform(.36, .49))
    forest.make('Three wooded spurs')
    houses.make('Chalets at dusk')


def _dial():
    # Set the stone annulus just outside the existing pair of meridian inlays.
    material('Honed stone', (.022, .038, .064), rough=.7)
    material('Joint', (.004, .009, .017), rough=.85)
    work = Batch()
    for i in range(48):
        a = tau*i/48
        rows = []
        for j in range(5):
            t = a+.002 + j*(tau/48-.004)/4
            rows.append([(r*cos(t), r*sin(t), z) for r, z in
                         [(3.10, -.205), (3.10, -.195), (3.39, -.195), (3.39, -.205)]])
        work.rings(rows, 'Honed stone')
        for j in range(3):
            t = a+j*tau/144
            length = .17 if i % 4 == 0 and j == 0 else (.09 if j == 0 else .041)
            r = 3.105+length/2
            work.box((r*cos(t), r*sin(t), -.194), (length, .015 if j else .024, .005),
                     'stage bronze' if j == 0 else 'Joint', (0, 0, t))
        if i % 4 == 0:
            x, y = 3.33*cos(a), 3.33*sin(a)
            work.rod((x, y, -.196), (x, y, -.187), .032, 'stage bronze', 12, .025)
    work.make('Segmented azimuth dial')


def _lanterns(scene):
    material('Opal lamp', (1, .44, .136), rough=.36, emit=1.65)
    metal, glass = Batch(), Batch()
    for x in (-3.18, 3.18):
        y = 3.62
        metal.box((x, y, -.145), (.42, .42, .11), 'stage basalt')
        metal.box((x, y, -.082), (.385, .385, .024), 'stage bronze')
        for z, top, r, end, key in [
            (-.07, .025, .166, .127, 'stage zinc'), (.025, .051, .16, .16, 'stage bronze'),
            (.29, .32, .18, .18, 'stage bronze'), (.32, .411, .19, .044, 'stage basalt'),
            (.411, .448, .047, .03, 'stage bronze'),
        ]:
            metal.rod((x, y, z), (x, y, top), r, key, 8, end)
        glass.rod((x, y, .05), (x, y, .29), .117, 'Opal lamp', 8, .135)
        for j in range(6):
            a = (j+.25)*tau/6
            metal.rod((x+.127*cos(a), y+.127*sin(a), .045),
                      (x+.146*cos(a), y+.146*sin(a), .30), .012, 'stage bronze', 6)
        bulb = bpy.data.lights.new('Lantern spill', 'POINT')
        bulb.color, bulb.energy, bulb.shadow_soft_size = (1, .32, .089), 24, .21
        bulb.use_shadow = False
        bulb.use_custom_distance, bulb.cutoff_distance = True, 1.85
        lamp = bpy.data.objects.new('Lantern spill', bulb)
        lamp.location = (x, y-.09, .17)
        scene.collection.objects.link(lamp)
    metal.make('Bronze lantern cages', bevel=.003)
    glass.make('Amber opaline glass')


def dress(scene):
    """Add fixed scenery without changing the camera, timing or race rig."""
    rng = Random(1505)
    _peaks(rng)
    _woods(rng)
    _dial()
    _lanterns(scene)
