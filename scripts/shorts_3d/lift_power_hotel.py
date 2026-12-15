"""Twilight hotel section, light rig and schematic return circuit."""
from math import pi, sin, cos
from random import Random
import bpy
from mathutils import Vector
from engine.mesh import Batch, solid
from engine.materials import M, material
from engine.mesh import arc, line
from product_settings import configure_fast_eevee

LOW, HIGH, AXLE, R = 1.92, 11.10, 14.18, 1.32
FLOORS = [LOW+i*3.06 for i in range(4)]
RISER = 2.64


def studio(draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    configure_fast_eevee(s,draft)
    s.eevee.taa_render_samples = 3 if draft else 6
    s.render.use_motion_blur = False
    s.render.fps = 30
    s.frame_end = 1080
    s.view_settings.view_transform = 'AgX'
    s.view_settings.exposure = -.64
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.camera = bpy.data.objects.new('Bellhop',bpy.data.cameras.new('Bellhop'))
    s.collection.objects.link(s.camera)
    s.world = bpy.data.worlds.new('Dusk')
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (.24,.32,.55,1)
    bg.inputs[1].default_value = .64
    for name,p,power,size,color in [
        ('Apricot',(-6,-7,15),1810,4,(1,.79,.57)),
        ('Sky',(5,-4,7),748,4,(.47,.74,1)),
        ('Lobby',(-4,-5,3),415,3,(1,.7,.47)),
        ('Rim',(3,1,18),1800,4,(1,.58,.23))]:
        light = bpy.data.lights.new(name,'AREA')
        light.energy,light.color,light.size = power,color,size
        light.use_shadow = name=='Apricot'
        light.specular_factor = .26 if name!='Rim' else .72
        obj = bpy.data.objects.new(name,light)
        s.collection.objects.link(obj)
        obj.location = p
        obj.rotation_euler = (Vector((0,0,p[2]*.8))-Vector(p)).to_track_quat('-Z','Y').to_euler()
    M.clear()
    for key,rgb in dict(ink=(.007,.014,.033),night=(.016,.045,.103),wall=(.016,.038,.091),
                        trim=(.037,.088,.149),cream=(.96,.73,.43),porcelain=(.88,.93,1),
                        gold=(1,.51,.086),brass=(.72,.295,.049),iron=(.15,.22,.31),
                        chrome=(.66,.81,.94),red=(.98,.046,.018),rust=(.41,.014,.005),
                        jade=(.004,.66,.6),deep=(.006,.18,.19),leaf=(.018,.37,.2),
                        leather=(.51,.085,.017),berry=(.48,.016,.084),blue=(.025,.19,.69),
                        violet=(.19,.078,.38),wood=(.26,.066,.024)).items():
        metal = .56 if key in ('gold','brass','iron','chrome') else .12
        material(key,rgb,.28,metal,.09)
    for key,rgb,strength in [('neon',(.015,1,.29),8),('wire',(.006,.42,.21),1.35),
                             ('ivory',(1,.68,.28),3.4),('ice',(.27,.9,1),2.8),
                             ('sky',(.061,.091,.256),.86),('city',(.037,.055,.157),.68),
                             ('far',(.39,.37,.49),1.2),('amber',(1,.32,.04),1.55)]:
        material(key,rgb,emit=strength)
    for i in range(4):
        material('suite'+str(i),(1,.38,.041),rough=.89,emit=0)
    return s


def letters(body,p,size,key,parent=None):
    curve = bpy.data.curves.new(body,'FONT')
    curve.body,curve.size = body,size
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.extrude = .009
    curve.bevel_depth = .002
    curve.materials.append(M[key])
    obj = bpy.data.objects.new(body,curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent,obj.location = parent,p
    obj.rotation_euler.x = pi/2
    return obj


def skyline():
    rng = Random(87)
    b = Batch()
    b.box((0,27,8),(100,1,100),'sky')
    for i in range(120):
        x,z = rng.uniform(-30,30),rng.uniform(6,30)
        b.box((x,25,z),(.034,.04,.034),'ivory')
    for i in range(-10,11):
        x = i*2.19
        h = rng.uniform(4,13)
        b.box((x,13,h-12),(2.13,2,24),'city')
        b.box((x,13,h+.27),(1.45,1.25,.54),'city')
        for j in range(26):
            for k in range(4):
                if rng.random()<.33:
                    b.box((x-.72+.48*k,11.95,h-.47-.64*j),(.22,.08,.28),'far')
    b.make('Blue hour across the bay')


def palm(b,x,y,z):
    b.rod((x,y,z),(x,y,z+.47),.18,'brass',24,.27)
    b.rod((x,y,z+.44),(x,y,z+.51),.28,'gold',24)
    for i in range(11):
        a = 2.4*i
        d = .2+.11*(i%4)
        top = z+1.5-d
        tip = (x+cos(a)*d,y+sin(a)*d,top)
        b.rod((x,y,z+.48),tip,.027,'leaf',6,.108)
        b.rod(tip,(x+cos(a)*d*1.4,y+sin(a)*d*1.4,top+.21),.108,'leaf',6,.003)


def facade(b):
    for side in (-1,1):
        x = side*3.58
        b.box((x,.65,6.41),(2,3.1,12.9),'wall')
        for k in (-.92,.92):
            b.box((x+k,-1,6.5),(.14,.29,13),'cream')
            b.box((x+k,-1.16,6.5),(.052,.041,13),'gold')
        for i,z in enumerate(FLOORS):
            b.box((x,-.99,z),(1.48,.2,2.28),'night')
            b.box((x,-1.1,z),(1.31,.05,2.13),'gold')
            b.box((x,-1.15,z),(1.23,.07,2.04),'suite'+str(i) if side>0 else 'amber')
            for k in (-1,1):
                b.box((x+k*.495,-1.2,z),(.213,.06,2.02),'rust')
                b.box((x+k*.44,-1.24,z),(.053,.033,2),'brass')
            b.box((x,-1.22,z+.56),(1.35,.08,.067),'night')
            b.box((x,-1.23,z),(.055,.08,2.12),'night')
            # Leave a clear channel for the riser beside the right balconies.
            inset = .164 if side>0 else 0
            b.box((x+inset,-1.06,z-1.27),(2.10-inset*2,1.18,.21),'cream')
            b.box((x+inset,-1.65,z-1.27),(2.02-inset*2,.055,.074),'brass')
            for k in range(-5,6):
                b.box((x+.154*k,-1.5,z-.89),(.024,.036,.59),'night')
            b.box((x,-1.5,z-.59),(1.75,.091,.074),'gold')
            if side<0:
                letters(str(i+1),(-2.68,-1.23,z),.29,'ivory')
        for i in range(3):
            b.box((x+inset,.2,12.92+i*.2),(2.15-inset*2-.26*i,3.23-.25*i,.2),'gold' if i==1 else 'cream')
        if side>0:
            palm(b,x,-.62,13.42)
        palm(b,x,-1.87,.08)
    b.box((-3.63,-.65,14.4),(2.08,.35,.74),'night')
    letters('H O T E L',(-3.63,-.85,14.41),.372,'ivory')
    for x in (-4.26,-2.84):
        b.box((x,-.65,13.78),(.089,.1,.84),'brass')


def tower():
    skyline()
    b = Batch()
    facade(b)
    b.box((0,1.75,7.99),(5.44,.68,16),'night')
    for i in range(-12,13):
        b.box((i*.21,1.34,7.78),(.122,.13,15.47),'wall')
    for i in range(6):
        b.box((0,1.19,.33+i*3.06),(5.3,.19,.12),'trim')
    for x in (-2.5,-.145,.49,2.15):
        b.box((x,.45,6.65),(.10,.18,13.28),'iron')
        b.box((x,.33,6.65),(.058,.085,13.28),'chrome')
        for z in FLOORS:
            b.box((x,.91,z),(.17,.84,.13),'trim')
    for x in (-2.58,2.58):
        b.box((x,.3,14.28),(.23,2.44,2.81),'trim')
        b.box((x,-.96,14.28),(.12,.084,2.81),'gold')
    for i in range(4):
        b.box((0,.41,15.71+i*.17),(5.66-i*.32,3.22-i*.31,.17),'brass' if i%2 else 'cream')
        b.box((0,.16,-.09-i*.21),(9.85+.27*i,5.1+.27*i,.21),'brass' if i==1 else 'night')
    for x in (-1.32,1.32):
        for dx in (-.39,.39):
            b.rod((x+dx,0,0),(x+dx,0,.36),.116,'iron')
            b.rod((x+dx,0,.36),(x+dx,0,.43),.146,'gold')
    b.make('Grand Hotel • limestone and bronze',bevel=.009)


def circuit():
    b = Batch()
    # Diagram sits on the section plane, forward of the traction ropes.
    y = -1.28
    path = [(1.15,y,AXLE),(RISER,y,AXLE),(RISER,y,LOW)]
    b.box((RISER,y+.13,8.025),(.32,.14,12.62),'ink')
    line(b,path,.082,'deep')
    b.rod((1.16,-.48,AXLE),(1.16,y,AXLE),.083,'deep',16)
    b.rod((1.16,y+.04,AXLE),(1.16,y-.08,AXLE),.098,'wire',16)
    for z in FLOORS:
        line(b,[(RISER,y,z),(3.04,y,z)],.058,'deep')
        b.rod((RISER,y+.03,z),(RISER,y-.04,z),.102,'gold',18)
    b.box((2.03,y,AXLE),(.75,.31,1.09),'gold')
    b.box((2.03,y-.17,AXLE),(.655,.059,.97),'night')
    b.box((2.03,y-.21,AXLE),(.63,.033,.3),'deep')
    for i in (-1,0,1):
        b.box((2.03+i*.15,y-.21,AXLE-.32),(.071,.044,.055),'ice')
    b.make('Power return • diagram',bevel=.009)
    letters('DRIVE',(2.03,y-.23,AXLE+.29),.176,'ivory')
    wire = Batch()
    line(wire,[(1.15,y-.07,AXLE),(1.65,y-.07,AXLE)],.03,'wire')
    line(wire,[(2.41,y-.07,AXLE),(RISER,y-.07,AXLE),(RISER,y-.07,LOW)],.033,'wire')
    for z in FLOORS:
        line(wire,[(RISER,y-.07,z),(3.04,y-.07,z)],.032,'wire')
    return wire.make('Live bus')
