"""Shanghai diorama. The doorway faces south, with the stem of the T behind it."""
import bpy
import random
from math import pi, sin, cos, tau
from engine.mesh import Batch, solid, group
from engine.materials import material, M

def palette():
    for name,rgb in dict(brick=(.59,.13,.052),brick2=(.39,.066,.028),sand=(.86,.69,.46),
                         jade=(.018,.22,.206),slate=(.043,.085,.115),slab=(.44,.47,.47),
                         cloud=(.48,.67,.77),mirror=(.135,.30,.41),jack=(.007,.26,.91),
                         gold=(1,.49,.003),mulberry=(.48,.016,.06),skin=(.94,.54,.29)).items():
        material(name,rgb,.3 if name in ['mirror','jack','gold'] else .61,grain=3 if name=='brick' else 0)
    material('chrome',(.68,.8,.84),.2,.7)
    material('sign',(1,.78,.28),emit=.7)

def text(parent,title,p,size,key):
    curve=bpy.data.curves.new(title,'FONT')
    curve.body=title
    curve.align_x=curve.align_y='CENTER'
    curve.size=size
    curve.extrude=.014
    curve.materials.append(M[key])
    ob=bpy.data.objects.new(title,curve)
    bpy.context.scene.collection.objects.link(ob)
    ob.location=p
    ob.rotation_euler.x=pi/2
    ob.parent=parent

def school():
    root=group('School')
    b=Batch()
    rand=random.Random(418)
    for y,w,d in [(6,36,12),(27,12,30)]:
        b.box((0,y,1.99),(w+.38,d+.2,.58),'concrete')
        b.box((0,y,2.47),(w+.2,d+.14,.38),'slate')
        b.box((0,y,11.4),(w,d,17.6),'brick')
        for z in (6.1,9.6,13.1,16.6,20.1):
            b.box((0,y,z),(w+.25,d+.23,.19),'sand')
            b.box((0,y,z-.18),(w+.11,d+.12,.13),'brick2')
        b.box((0,y,20.39),(w+.62,d+.56,.4),'cream')
        b.box((0,y,20.65),(w,d,.2),'slate')
        for side in (-1,1):
            b.box((side*w/2,y,20.95),(.22,d,.77),'brick2')
            b.box((0,y+side*d/2,20.95),(w,.22,.77),'brick2')
            for lateral in (True,False):
                span=d if lateral else w
                def face(x,h,z,wide,thick,height,key):
                    if lateral:
                        b.box((side*(w/2+h),y+x,z),(thick,wide,height),key)
                    else:
                        b.box((x,y+side*(d/2+h),z),(wide,thick,height),key)
                for i in range(span//3):
                    x=-span/2+1.5+i*3
                    if not lateral and abs(x)<3 and ((y==6 and side<0) or (y==6 and abs(x)<6)):
                        continue
                    face(x-1.41,.065,11.38,.28,.22,17.6,'brick2')
                    for floor in range(5):
                        z=4.48+3.5*floor
                        face(x,.085,z,2.11,.17,2.5,'sand')
                        face(x,.193,z,1.88,.067,2.24,rand.choice(['glass','deep','slate']))
                        face(x,.24,z+.44,1.92,.07,.088,'white')
                        face(x,.24,z,.09,.077,2.25,'cream')
                        face(x,.18,z-1.28,2.32,.44,.16,'cream')
                        face(x,.16,z+1.31,2.23,.29,.15,'brick2')
    for x in (-11,8,13):
        b.box((x,6,21.6),(3,3,1.7),'concrete')
        for j in range(4):
            b.box((x,4.47,21+j*.31),(2.65,.09,.14),'slate')
    for i in range(4):
        b.box((0,16+i*6,21),(9,2,.7),'mirror')
    for i in range(85):
        z=2.75+i*.203
        for sign in (-1,1):
            b.box((sign*10.5,-.012,z),(15,.03,.022),'brick2')
    b.box((0,-.32,12.05),(6.2,.65,18.85),'sand')
    for x in (-2.83,2.83):
        b.box((x,-.74,11.8),(.44,.32,18.45),'cream')
    for x in (-1.52,0,1.52):
        b.box((x,-.69,12.3),(1.31,.14,9.2),'jade')
        for i in range(8):
            b.box((x,-.78,8.2+i*1.15),(1.33,.09,.085),'cream')
    b.box((0,-.67,4.3),(4.4,.2,3.42),'ink')
    for x in (-1.58,1.58):
        b.box((x,-.82,4.26),(.9,.09,3.09),'deep')
    solid('Door panel',(0,-.84,4.25),(2.08,.17,3.12),'red',root,.035)
    for x in (-.52,.52):
        b.box((x,-.945,5),(.8,.05,1.24),'glass')
        b.box((x*.28,-.98,4),(.075,.11,.56),'sign')
    b.box((0,-1.04,6.05),(6.68,2.4,.25),'cream')
    b.box((0,-.85,6.88),(5.32,.22,1.26),'jade')
    text(root,'S C H O O L',(0,-.985,6.88),.88,'white')
    for r,y,k in [(1.64,-.75,'slate'),(1.46,-.93,'white')]:
        b.rod((0,y+.14,19),(0,y,19),r,k,48)
    for i in range(12):
        a=i*tau/12
        b.box((1.23*sin(a),-1,19+1.23*cos(a)),(.075,.11,.21),'ink',(0,a,0))
    for a,l in [(-.84,.76),(.95,1.12)]:
        b.rod((0,-1.09,19),(l*sin(a),-1.09,19+l*cos(a)),.081,'ink')
    b.box((0,-.37,21.62),(6.8,1.3,.32),'cream')
    b.make('Masonry and clock',root)
    return root

def district():
    b=Batch()
    rng=random.Random(96)
    b.box((30,0,-.36),(850,850,.62),'road')
    b.box((30,24,-.15),(155,72,.3),'slab')
    for i in range(-12,28):
        b.box((4*i,24,.002),(.033,72,.004),'grey')
        b.box((i*5,-17,.004),(2.6,.14,.014),'white')
        b.box((i*5,-21,.004),(2.6,.14,.014),'white')
    for y in range(-10,60,4):
        b.box((30,y,.003),(155,.039,.005),'grey')
    for y in [-12,-26]:
        b.box((30,y,.08),(155,.31,.19),'white')
        b.box((30,y+(.55 if y==-26 else -.55),.002),(155,.12,.015),'yellow')
    for x in [-29,26,89]:
        for i in range(14):
            b.box((x,-12.5-i,.007),(4,.52,.016),'white')
    for i in range(-5,25):
        x=i*4
        b.box((x,-4,.025),(1.38,.24,.04),'white')
        if i%2==0:
            b.rod((x,-8,0),(x,-8,.87),.29,'orange',8,.07)
            b.rod((x,-8,.42),(x,-8,.57),.192,'white',8,.15)
            b.box((x,-8,.04),(.68,.68,.08),'ink')
    for i in range(-6,10):
        for j in range(3):
            x=i*19+rng.uniform(-2,2)
            y=75+j*25
            w=rng.uniform(12,17)
            h=rng.randrange(6+j*5,16+j*10)*3
            b.box((x,y,h/2),(w,17,h),rng.choice(['mirror','slate','cloud']))
            b.box((x,y,h+1),(w*.6,10,2),'grey')
            for z in range(3,h+1,3):
                b.box((x,y,z),(w+.18,17.16,.44),'cloud')
            for a in [-.47,-.25,0,.25,.47]:
                b.box((x+w*a,y-8.56,h/2),(.21,.2,h),'concrete')
    for x in (-45,108):
        for y in range(0,80,16):
            b.box((x,y,10),(15,14,20),'sand')
            for z in range(2,20,3):
                b.box((x,y,z),(15.1,14.1,1.75),'mirror')
    for x,y in [(x,y) for x in range(-34,105,7) for y in (-39,54) if y>0 or not -10<x<38]+[(-25,8),(91,29)]:
        b.rod((x,y,0),(x,y,5),.27,'wood',8,.15)
        for _ in range(6):
            a=x+rng.uniform(-1.6,1.6)
            c=y+rng.uniform(-1.6,1.6)
            z=rng.uniform(4.3,6.7)
            b.rod((a,c,z-2),(a,c,z),.45,'pine',8,2.1)
            b.rod((a,c,z),(a,c,z+2.6),2.1,rng.choice(['leaf','lime','pine']),8,.62)
    for x,y in [(-25,39),(74,52)]:
        for j in (-.7,.7):
            b.box((x+j,y,19),(.32,1.4,38),'yellow')
        for z in range(38):
            b.box((x,y,z),(1.75,1.46,.13),'orange')
        b.box((x-6,y,37),(32,1.44,1.11),'yellow')
        b.box((x+8,y,36),(3,2,2.5),'grey')
        b.rod((x-18,y,37),(x-18,y,27),.07,'ink')
        b.box((x-18,y,27),(.8,.8,1.1),'orange')
    b.make('Huangpu streets')
