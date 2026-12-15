"""A compressed landscape, moving design section and illustrative alternative."""
import random
from math import pi,cos,sin,tau
from engine.mesh import Batch, solid, group


def depression(x):
    t=max(0,min(1,(abs(x)-11)/55))
    return .5+.5*cos(pi*t)


def road():
    b=Batch()
    for x in range(-80,81,2):
        b.box((x,0,.62),(2,10,1.16),'road')
        for sign in [-1,1]:
            b.box((x,sign*4.14,1.215),(2,.155,.023),'white')
            b.box((x,sign*4.78,1.39),(2,.43,.39),'concrete')
        if x%6==0:
            b.box((x,0,1.22),(2,.162,.022),'white')
    b.box((1.35,0,1.223),(.123,9.08,.033),'ink')
    o=b.make('Continuous roadway')
    o.shape_key_add(name='Flat')
    key=o.shape_key_add(name='Bowl')
    for v in key.data:
        v.co.z-=8.8*depression(v.co.x)
    return o,key


def alternatives():
    root=group('What if')
    leaf=group('Bascule',root,(-10,0,3.9))
    b=Batch()
    b.box((9.95,0,-.43),(19.9,9.8,.8),'road')
    for sign in (-1,1):
        b.box((9.95,sign*4.76,-.38),(19.91,.35,1.05),'blue')
        b.box((9.95,sign*4.76,.23),(19.91,.38,.17),'cream')
        for i in range(20):
            b.box((i+.4,sign*4.96,-.27),(.105,.075,.71),'steel')
        b.box((9.95,sign*4,.002),(19.9,.12,.025),'white')
    for i in range(4):
        b.box((2+i*5,0,.002),(2,.13,.025),'white')
    b.make('Draw span',leaf)
    solid('Tip',(19.53,-5.03,-.37),(.84,.12,.88),'orange',leaf,.03)
    b=Batch()
    for sign in (-1,1):
        b.box((sign*45,0,3.395),(70,10,.95),'road')
        for y in [-4.78,4.78]:
            b.box((sign*45,y,3.56),(70,.43,1.12),'concrete')
            b.box((sign*45,y*.83,3.888),(70,.146,.033),'white')
        for i in range(12):
            b.box((sign*(12+i*6),0,3.889),(2.1,.15,.033),'white')
        for x in range(12,80,12):
            b.box((sign*x,0,1.12),(2,9.38,3.62),'concrete')
        b.rod((sign*11,-5.01,3.4),(sign*11,-5.17,3.4),.51,'ink',24)
    for sign in (-1,1):
        for y in [-4.6,4.6]:
            b.rod((12.1*sign,y,3.71),(12.1*sign,y,7.1),.083,'steel')
            b.box((12.1*sign,y,6.84),(.35,.38,.97),'ink')
            for face in (-1,1):
                b.rod((12.1*sign+.18*face,y,7.05),(12.1*sign+.21*face,y,7.05),.14,'brake')
    b.make('Approaches',root)
    return root,leaf


def crossing():
    frame=group('Cutaway')
    near=group('Foreground bank')
    b=Batch()
    for sign in [-1,1]:
        for side in [-1,1]:
            x=sign*44.75
            g=Batch()
            g.box((x,side*9.84,-3.87),(69.5,9.34,10.1),'soil')
            g.box((x,side*9.84,1.22),(69.5,9.4,.16),'grass')
            g.box((x,side*14.6,.56),(69.5,.49,1.56),'concrete')
            g.box((x,side*5.21,-3.67),(69.5,.47,10.35),'concrete')
            for j in range(11,79,3):
                g.box((sign*j,side*4.958,-3.66),(.047,.044,10.25),'grey')
            for j in range(10,80,2):
                g.box((sign*j,side*5.14,1.94),(.075,.081,.97),'steel')
            g.box((x,side*5.14,2.44),(69.6,.087,.09),'white')
            g.box((x,side*7.24,1.32),(69.5,2.06,.042),'tile')
            g.make('Retaining wall',near if side<0 else frame)
        pier=Batch()
        pier.box((0,sign*5.65,-5.87),(20,1.24,5.05),'concrete')
        pier.box((0,sign*5.65,-3.46),(20,1.33,.25),'ink')
        pier.make('Portal',near if sign<0 else frame)
    b.box((0,0,-8.92),(21,10,.32),'concrete')
    b.make('Seats',frame)
    tray=group('Channel')
    solid('Beam',(0,0,-2.85),(20,13,1),'concrete',tray,.049)
    b=Batch()
    for side in (-1,1):
        b.box((9.5*side,0,-.56),(1,13,3.58),'concrete')
        b.box((9.5*side,0,1.29),(1.04,13,.154),'cream')
        for j in range(-6,7,2):
            b.rod((9.5*side,j,1.32),(9.5*side,j,2.32),.052,'steel')
        for h in (1.81,2.33):
            b.rod((9.5*side,-6,h),(9.5*side,6,h),.059,'steel')
        b.box((0,side*6.51,-3.12),(19.94,.042,.166),'orange')
        for x in range(-9,10,3):
            b.box((x,side*6.54,-2.62),(.81,.07,.087),'lamp')
    b.make('Parapets',tray)
    return frame,near,tray


def surroundings():
    rng=random.Random(381)
    b=Batch()
    b.box((0,201.5,-.312),(780,390,.624),'lake')
    b.box((0,137,.34),(650,84,1.28),'grass')
    for row in range(3):
        for j in range(-18,19):
            x,y=j*10+row*3,102+row*12+rng.random()*3
            h=rng.uniform(4,9)
            b.box((x,y,1+h/2),(7,7,h),rng.choice(['white','tile','cream','grey']))
            for sign in [-1,1]:
                b.box((x+sign*1.86,y,h+2.08),(4.51,7.99,.29),'tile',(0,sign*.57,0))
            b.poly([(x-3.5,y-3.5,h+1),(x+3.5,y-3.5,h+1),(x,y-3.5,h+3.28)],[(0,1,2)],'cream')
            for dx in [-2,0,2]:
                for z in [2.2,h-.16]:
                    b.box((x+dx,y-3.54,z),(1.04,.15,1.46),'glass')
    def tree(x,y,z,s):
        b.rod((x,y,z),(x,y,z+2.8*s),.155*s,'wood',7)
        c=rng.choice(['lime','pine','leaf'])
        b.rod((x,y,z+1.6*s),(x,y,z+3.6*s),.72*s,c,8,1.41*s)
        b.rod((x,y,z+3.6*s),(x,y,z+5.7*s),1.41*s,c,8,.26*s)
    for _ in range(145):
        tree(rng.uniform(-160,160),rng.uniform(96,110),1,rng.uniform(.57,1.4))
    rotors=[]
    for x in (-62,37,84):
        b.rod((x,126,0),(x,126,31),1.17,'white',12,.59)
        rotor=Batch()
        rotor.rod((0,.7,0),(0,-1,0),1.13,'white',16,.57)
        for j in range(3):
            a=j*tau/3
            rotor.rod((0,0,0),(13*sin(a),0,13*cos(a)),.77,'white',8,.06)
        rotors.append(rotor.make('Turbine',loc=(x,125,31)))
    b.make('Shoreline')
    solid('Near lake',(0,-201.5,-.31),(780,390,.62),'lake',group('Front sea'))
    scenery=group('Landscaping')
    b=Batch()
    for sign in (-1,1):
        for side in (-1,1):
            for i in range(16,78,6):
                tree(i*sign,side*rng.uniform(9.8,12.8),1.28,rng.uniform(.56,1.05))
            for i in (8.3,):
                for y in (8,19,31):
                    k='red' if sign==1 else 'green'
                    b.rod((i*sign,y*side,-1),(i*sign,y*side,2.09),.17,'ink')
                    b.rod((i*sign,y*side,1.24),(i*sign,y*side,2.14),.182,'white')
                    b.rod((i*sign,y*side,1.72),(i*sign,y*side,2.29),.19,k)
    first=len(b.verts)
    b.box((105,0,3.56),(50,10,.95),'concrete')
    b.box((105,0,4.051),(50,9.48,.07),'road')
    for x in (96,114,129):
        b.box((x,0,1.0),(2,9,4.18),'concrete')
    for x in range(81,131,5):
        b.box((x,0,4.105),(2.5,.18,.051),'white')
    b.box((154,0,.55),(48,29,1.1),'grass')
    b.box((154,0,2.49),(48,10,3.12),'concrete')
    for j in range(first,len(b.verts)):
        x,y,z=b.verts[j]
        b.verts[j]=(x,y,z-2.88*max(0,min(1,(96-x)/16)))
    b.make('Trees and bridge',scenery)
    return scenery,rotors
