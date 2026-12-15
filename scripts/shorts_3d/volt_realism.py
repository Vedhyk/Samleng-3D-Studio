"""An optional Art Deco detail pass. No changes to motion, framing or event cues."""
from math import sin, cos, tau, pi
from engine.mesh import Batch, arc
from engine.materials import M, material
from engine.surfaces import surface
from engine.finish import night_exterior, softbox
from lift_power_hotel import FLOORS, AXLE, R
from lift_power_machine import GROOVES


def cabin(root):
    b = Batch()
    # Inlaid rear wall, kick plates, skirting and a projecting handrail.
    for i in range(-3, 4):
        x = .264*i
        b.box((x,.704,-.016),(.253,.018,2.07),'walnut')
        b.box((x+.124,.692,-.016),(.009,.01,2.07),'brass')
    for z in (-.98,.98):
        b.box((0,.668,z),(1.82,.054,.072),'gold')
    for x in (-.765,.765):
        b.box((x,.66,.29),(.112,.078,.95),'iron')
        b.box((x,.614,.29),(.064,.026,.82),'ivory')
        for z in (-.135,.715):
            b.box((x,.605,z),(.12,.07,.056),'gold')
        b.rod((x,.594,-.38),(x,.63,-.38),.059,'chrome',24)
    for side in (-1,1):
        for i in range(10):
            b.box((side*.879,-.68+i*.14,-.02),(.028,.106,1.98),'walnut')
        b.box((side*.85,-.06,-.48),(.041,1.49,.042),'gold')
        b.box((side*.82,-.066,-1.055),(.029,1.58,.011),'brass')
    for z in (-.78,.59):
        b.box((0,z,-1.055),(1.61,.032,.011),'brass')
    for i in range(-4,5):
        b.box((0,-.935+i*.016,-1.059),(1.68,.007,.009),'iron')
    b.make('Cab • bookmatched walnut and brass inlay',root,.002)


def running_gear(rig):
    hub = Batch()
    for r in (.245,.31,.366):
        arc(hub,(0,-.541,0),r,r+.011,.016,'chrome')
    for i in range(12):
        a = tau*(i+.5)/12
        x,z = .279*sin(a),.279*cos(a)
        hub.rod((x,-.532,z),(x,-.563,z),.022,'chrome',6)
        x,z = 1.033*sin(a),1.033*cos(a)
        hub.rod((x,-.424,z),(x,-.436,z),.029,'iron',16)
        hub.rod((x,-.433,z),(x,-.45,z),.019,'chrome',6)
    hub.make('Rotating hub • flange and fasteners',rig['rotor'],.002)
    bed = Batch()
    for i in range(48):
        a = tau*i/48
        bed.box((.76*sin(a),.361,AXLE+.76*cos(a)),(.044,.07,.39),'iron',(0,a,0))
    bed.make('Recessed stator fins',bevel=.004)
    blocks = Batch()
    for i in range(-3,4):
        for x in (-.522,.522):
            y = -.456 if i==0 else -.436
            blocks.rod((x,y+.012,.327*i),(x,y-.01,.327*i),.053,'rust',24)
            blocks.rod((x,y,.327*i),(x,y-.018,.327*i),.031,'iron',6)
    blocks.make('Stack • recessed studs',rig['weight'],.002)


def shaft():
    b = Batch()
    for h in FLOORS:
        z = h-1.46
        for x in (-2.5,-.145,.49,2.15):
            b.box((x,.83,z),(.236,.69,.21),'iron')
            for dx in (-.086,.086):
                b.rod((x+dx,.49,z),(x+dx,.46,z),.024,'chrome',6)
        for x in (-1.31,1.32):
            b.box((x,1.065,z),(1.72,.085,.153),'ink')
            b.box((x,1.009,z),(1.66,.034,.026),'brass')
        for x in (-.3,.32):
            b.box((x,1.11,h),(.044,.054,3.06),'iron')
            for dz in (-.9,.9):
                b.box((x,1.068,h+dz),(.094,.058,.071),'trim')
        for x in (-2.29,2.36):
            b.box((x,1.04,h),(.143,.19,.67),'ink')
            b.box((x,.926,h),(.045,.043,.512),'ice')
    b.make('Shaft • landing brackets and work lights',bevel=.006)


def cables(scene, rig):
    # Preserve the animation driver on each straight leg. The crown is tangent at ±R.
    legs, crown = Batch(), Batch()
    for y in GROOVES:
        legs.rod((0,y,-1),(0,y,0),.049,'chrome',16)
        rows = []
        for i in range(97):
            a = i*pi/96
            row = []
            for j in range(16):
                t = -tau*j/16
                r = R+.049*cos(t)
                row.append((-r*cos(a),y+.049*sin(t),AXLE+r*sin(a)))
            rows.append(row)
        crown.rings(rows,'chrome',cap=False)
    scene.objects['Wrap across the crown'].hide_render = True
    crown.make('Crown • round rope grooves')
    for index, old in enumerate(rig['ropes']):
        old.hide_render = True
        rig['ropes'][index] = legs.make('Round steel ropes', loc=old.location)


def dusk():
    tree = M['sky'].node_tree
    shader = tree.nodes['Principled BSDF']
    xyz = tree.nodes.new('ShaderNodeSeparateXYZ')
    geo = tree.nodes.new('ShaderNodeNewGeometry')
    ramp = tree.nodes.new('ShaderNodeMapRange')
    ramp.inputs['From Min'].default_value = 10
    ramp.inputs['From Max'].default_value = 25
    color = tree.nodes.new('ShaderNodeValToRGB')
    color.color_ramp.elements[0].color = (.39,.17,.17,1)
    color.color_ramp.elements[1].color = (.006,.012,.064,1)
    color.color_ramp.elements.new(.46).color = (.046,.082,.23,1)
    tree.links.new(geo.outputs['Position'],xyz.inputs[0])
    tree.links.new(xyz.outputs['Z'],ramp.inputs[0])
    tree.links.new(ramp.outputs[0],color.inputs[0])
    for key in ('Base Color','Emission Color'):
        tree.links.new(color.outputs[0],shader.inputs[key])


def dress(scene, rig):
    cables(scene,rig)
    dusk()
    material('walnut',(.27,.079,.025))
    for name, keys in [('satin brass',('brass','gold')), ('turned steel',('chrome',)),
                       ('cast iron',('iron','trim')), ('enamel',('deep','jade')),
                       ('powder coat',('red','rust')), ('limestone',('cream',)),
                       ('walnut',('walnut',))]:
        for key in keys:
            surface(M[key],name)
    cabin(rig['car'])
    running_gear(rig)
    shaft()
    night_exterior(scene,scene.objects['Apricot'],scene.objects['Sky'])
    scene.objects['Sky'].data.energy *= .58
    scene.objects['Apricot'].data.size = 2.4
    softbox(scene,'Long reflection',(-3,-2,8),(0,0,7),(1,.53,.25),300,(.32,11))
    softbox(scene,'Shaft wash',(3,-2,8),(0,0,7),(.22,.64,1),285,(.48,10))
    softbox(scene,'Machine edge',(-2,-3,15),(0,0,14),(1,.82,.48),170,(2,.23))
    lamp = softbox(scene,'Cab practical',(0,-.12,.99),(0,.2,-.65),(1,.72,.45),36,(1.28,.66))
    lamp.parent = rig['car']
    lamp.data.use_shadow = True
