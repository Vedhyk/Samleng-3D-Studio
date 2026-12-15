"""Daylight, finishes and profiled steel in the XZ plane. Axle runs on Y."""
from math import sin, cos, tau, pi
import bpy
from mathutils import Vector
from lake_art import Batch, M, material, setup_light

R = 6.6
OFFSET = .46
H = R + OFFSET
END = 6.4


def light(preview):
    scene = setup_light(preview)
    scene.camera.name = 'Canal camera'
    scene.camera.data.clip_end = 350
    scene.view_settings.exposure = .32
    sun = bpy.data.objects['Noon']
    sun.rotation_euler = (.67, .55, .14)
    sun.data.energy = 4.15
    sun.data.angle = .12
    sun.data.color = (1,.885,.715)
    scene.world.node_tree.nodes.get('Background').inputs[1].default_value = .67
    material('pearl', (.78,.84,.88), .28,.34)
    material('rim', (.88,.94,.96), .23,.52)
    material('shadow', (.045,.106,.144), .32,.48)
    material('rivet', (.24,.36,.40), .24,.66)
    material('petrol', (.022,.228,.28), .31,.48)
    material('brass', (.98,.475,.056), .27,.58,.075)
    material('lemon', (1,.68,.054), .27,.24,.25)
    material('cabin', (.98,.019,.006), .225,.17,.14)
    material('hull', (.605,.009,.003), .225,.21,.12)
    material('butter', (1,.845,.54), .27,.14)
    material('pane', (.009,.054,.086), .125,.41)
    material('bluebell', (.021,.22,.37), .29,.28)
    material('spray', (.64,.97,1), .19,.18,.27)
    material('pool', (.003,.41,.52), .18,.15,.12)
    material('section', (.006,.56,.76), .25,.06,.32)
    material('lagoon', (.003,.143,.184), .21,.18,.08)
    material('bench', (.009,.043,.085), .52,0,.19)
    material('slate', (.023,.089,.153), .36,.14)
    material('topaz', (1,.337,.01), .24,.24,.38)
    # The submerged portion turns amber exactly at the tabletop water plane.
    tree = M['topaz'].node_tree
    link = tree.links.new
    geo = tree.nodes.new('ShaderNodeNewGeometry')
    xyz = tree.nodes.new('ShaderNodeSeparateXYZ')
    above = tree.nodes.new('ShaderNodeMath')
    above.operation = 'GREATER_THAN'
    above.inputs[1].default_value = 25
    mix = tree.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value = (1,.369,.004,1)
    mix.inputs[2].default_value = (.088,.018,.014,1)
    link(geo.outputs['Position'],xyz.inputs[0])
    link(xyz.outputs['Z'],above.inputs[0])
    link(above.outputs[0],mix.inputs[0])
    for key in ('Base Color','Emission Color'):
        link(mix.outputs[0],tree.nodes.get('Principled BSDF').inputs[key])
    material('mist', (.224,.431,.47), .8,0,.14)
    material('moor', (.185,.35,.175), grain=.12)
    material('gorse', (.59,.621,.099), grain=.42)
    material('moss', (.222,.408,.058), grain=.52)
    material('fir', (.021,.118,.078))
    material('birch', (.47,.66,.113))
    material('stone', (.55,.57,.506), grain=2.4)
    for key, strength in (('lagoon',.25),('pool',.095)):
        tree = M[key].node_tree
        nodes = tree.nodes
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 2.85
        noise.inputs['Detail'].default_value = 3
        noise.inputs['Roughness'].default_value = .56
        coord = nodes.new('ShaderNodeTexCoord')
        mapping = nodes.new('ShaderNodeVectorMath')
        mapping.operation = 'MULTIPLY'
        mapping.inputs[1].default_value = (.52,2.1,1)
        links = tree.links
        links.new(coord.outputs['Object'], mapping.inputs[0])
        links.new(mapping.outputs[0], noise.inputs['Vector'])
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = strength
        bump.inputs['Distance'].default_value = .059
        links.new(noise.outputs['Fac'],bump.inputs['Height'])
        links.new(bump.outputs[0],nodes.get('Principled BSDF').inputs['Normal'])
    return scene


def arc(batch, center, inner, outer, depth, key, start=0, stop=tau, count=96):
    """A closed section follows an arc. Open segments get end caps."""
    x,y,z = center
    rows = []
    for i in range(count+1):
        a = start+(stop-start)*i/count
        rows.append([(x+r*sin(a),y+t*depth/2,z+r*cos(a))
                     for r,t in ((inner,1),(outer,1),(outer,-1),(inner,-1))])
    batch.rings(rows,key,abs(stop-start-tau)>.0001)


def line(batch, points, radius, key, n=10):
    for a,b in zip(points,points[1:]):
        batch.rod(a,b,radius,key,n)


def curve(p,q,r,s,n=22):
    return [tuple(a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+d*t**3
                  for a,b,c,d in zip(p,q,r,s)) for t in (i/n for i in range(n+1))]


def plate(batch, outline, y, depth, key):
    from mathutils.geometry import tessellate_polygon
    pts = [Vector((x,z,0)) for x,z in outline]
    if sum(a.x*b.y-a.y*b.x for a,b in zip(pts,pts[1:]+pts[:1])) < 0:
        pts.reverse()
    n = len(pts)
    tris = tessellate_polygon([pts])
    faces = list(tris)+[tuple(n+j for j in reversed(t)) for t in tris]
    faces += [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    batch.poly([(p.x,y+side*depth/2,p.y) for side in (-1,1) for p in pts],faces,key)


def lens(scene, target, az, elevation, width, focal=55):
    """Width at the subject plane is in model units for a portrait sensor."""
    cam = scene.camera
    cam.data.lens = focal
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.sensor_height = 36
    eye = Vector((cos(elevation)*sin(az),-cos(elevation)*cos(az),sin(elevation)))
    cam.location = Vector(target)+eye*(width*focal/(36*9/16))
    cam.rotation_euler = (-eye).to_track_quat('-Z','Y').to_euler()


def progress(f,a,b):
    return min(1,max(0,(f-a)/(b-a)))


def ease(f,a,b):
    t = progress(f,a,b)
    return t*t*(3-2*t)
