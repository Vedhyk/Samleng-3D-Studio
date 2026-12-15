from math import pi,cos,sin,tau
from engine.mesh import group, Batch, solid
from school_feet import arc
from mathutils import Vector

def flatbed():
    b=Batch()
    b.box((0,0,.89),(14,2.5,.46),'slate')
    b.box((-1.66,0,1.32),(11.5,2.8,.43),'yellow')
    for i in range(14):
        b.box((i*.8-7,0,1.54),(.75,2.6,.07),'wood')
        b.box((i*.8-7,-1.41,1.29),(.43,.06,.22),'ink')
    b.box((5.8,0,1.61),(3.1,2.68,1.5),'red')
    b.box((5.67,0,2.84),(2.85,2.59,1.25),'glass')
    b.box((5.62,0,3.55),(3.14,2.74,.29),'red')
    b.box((4.48,0,2.83),(.57,2.7,1.25),'red')
    b.box((7.4,0,1),( .21,2.72,.35),'steel')
    for side in [-1,1]:
        b.box((7.37,side*.99,1.45),(.1,.51,.23),'lamp')
        b.box((6.74,side*1.51,2.65),(.22,.52,.57),'ink')
        for x in (-6.27,-4.87,-3.47,3.41,6.2):
            for r,k,d in [(.67,'tyre',1.45),(.39,'steel',1.49),(.21,'slate',1.52)]:
                b.rod((x,side*.86,.67),(x,side*d,.67),r,k,20)
    return b.make('What if truck')

def ball(b,x,y,z,w,d,h,k):
    b.rings([[(x+w*cos(a)*cos(i*tau/16),y+d*cos(a)*sin(i*tau/16),z+h*sin(a))
               for i in range(16)] for a in [-1.56,-1.08,-.5,0,.5,1.08,1.56]],k)

def child():
    kid=group('Late pupil')
    b=Batch()
    ball(b,.055,0,.96,.185,.206,.315,'yellow')
    ball(b,.11,0,1.39,.229,.223,.25,'skin')
    ball(b,.058,0,1.49,.25,.246,.203,'ink')
    ball(b,.092,0,1.605,.26,.25,.15,'red')
    b.box((.319,0,1.58),(.29,.38,.044),'red')
    for side in (-1,1):
        ball(b,.285,.12*side,1.41,.036,.028,.049,'ink')
        ball(b,.05,.21*side,1.36,.05,.044,.062,'skin')
    ball(b,.338,0,1.349,.047,.047,.044,'skin')
    b.make('Cap and uniform',kid)
    solid('Schoolbag',(-.18,0,1.01),(.27,.46,.52),'blue',kid,.082)
    solid('Pocket',(-.317,0,.942),(.105,.367,.25),'jack',kid,.039)
    legs=[]
    for side in [-1,1]:
        arm=group('Shoulder',kid,(.062,side*.21,1.13))
        b=Batch()
        b.rod((0,0,0),(-.05,0,-.265),.082,'yellow')
        b.rod((-.05,0,-.265),(.17,0,-.29),.061,'skin')
        ball(b,.17,0,-.29,.076,.076,.076,'skin')
        b.make('Sleeve',arm)
        hip=group('Hip',kid,(0,.095*side,.769))
        knee=group('Knee',hip,(0,0,-.34))
        b=Batch()
        b.rod((0,0,0),(0,0,-.36),.102,'slate')
        b.make('Shorts',hip)
        b=Batch()
        b.rod((0,0,0),(0,0,-.3),.072,'skin')
        b.rod((0,0,-.167),(0,0,-.34),.08,'white')
        b.make('Socks',knee)
        shoe=solid('Sneaker',(0,0,-.34),(.293,.183,.134),'red',knee,.048)
        legs.append((arm,hip,knee,shoe))
    return kid,legs

def course():
    root=group('Survey lines')
    b=Batch()
    x,y,a=arc(64)
    path=[(-18,0),(18,0),(18,12),(6,12),(6,42),(-6,42),(-6,12),(-18,12),(-18,0)]
    corners=[Vector((x+i*cos(a)-j*sin(a),y+j*cos(a)+i*sin(a),.068)) for i,j in path]
    for v,w in zip(corners,corners[1:]):
        b.rod(v,w,.39,'orange',8)
    for i in range(0,64,3):
        x,y,a=arc(i)
        b.box((x+1.5+sin(a)*2,y-cos(a)*2,.04),(1.85,.75,.05),'ink',(0,0,a))
    b.make('Arrival outline',root)
    marker=solid('Survey marker',(0,0,0),(2.9,1.35,.12),'red',root)
    return root,marker
