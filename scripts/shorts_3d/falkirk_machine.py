"""Sculpted double crescents, through bearings, geared section and troughs."""
from math import sin, cos, tau, pi
from engine.mesh import Batch, group, solid
from falkirk_art import R, H, OFFSET, END
from engine.mesh import arc, curve, plate, line
from falkirk_boat import launch


def blades(rotor,y,face):
    main, trim = Batch(), Batch()
    for sign in (-1,1):
        c = (0,y,R*sign)
        arc(main,c,1.965,2.37,.73,'pearl',count=128)
        arc(trim,(0,y+face*.375,R*sign),2.025,2.135,.05,'petrol')
        arc(trim,(0,y+face*.386,R*sign),1.969,2.008,.072,'rim')
        arc(trim,(0,y-face*.392,R*sign),1.96,2.22,.09,'shadow')
        # Convex spine breaks into a swept axe tip and concave throat.
        spine = curve((1.52,0),(1.53,3.06),(2.37,5.03),(2.37,R))
        tip = (-4.96,R-1.24)
        throat = curve(tip,(-2.23,R+.12),(-1.46,3.5),(-1.52,0))
        # Trim the inner boundary against the open bearing seat.
        inner = [(2.32*cos(t),R+2.32*sin(t)) for t in (pi+i*pi/48 for i in range(49))]
        # Follow the top of the blade only as far as its tangent to the ring.
        wing = spine+list(reversed(inner))[1:]+[(-2.32,R+.3),(-2.12,R+.91),(-1.45,R+1.83)]
        wing += curve(wing[-1],(-2.87,R+1.52),(-4.39,R+.23),tip)[1:]
        wing += throat[1:]
        plate(main,[(x*sign,z*sign) for x,z in wing],y,.69,'pearl')
        edge = [(sign*x,y+face*.353,sign*z) for x,z in throat[1:]]
        line(trim,edge,.041,'rim')
        stripe = curve((-1.055,1.03),(-1.04,2.88),(-1.45,3.81),(-1.95,4.38))
        line(trim,[(sign*x,y+face*.359,sign*z) for x,z in stripe],.041,'petrol')
        for j in range(36):
            a = tau*j/36
            x,z = 2.084*cos(a),R*sign+2.084*sin(a)
            trim.rod((x,y+face*.393,z),(x,y+face*.436,z),.037,'rim',8)
        for j in range(1,8):
            z = sign*(1.5+.33*j)
            trim.rod((.95*sign,y+.34*face,z),(.95*sign,y+.378*face,z),.046,'rivet',8)
    main.make('Crescent webs and bored eyes',rotor,.021)
    trim.make('Bearing races and fasteners',rotor)


def trough(label):
    root = group(label)
    bowl, bits = Batch(), Batch()
    # The gondola pivots above its water surface. The flat floor blends into chines.
    section = [(-1.744,.18),(-1.73,-.35),(-1.52,-.76),(-1.12,-1.03),
               (1.12,-1.03),(1.52,-.76),(1.73,-.35),(1.744,.18)]
    for a,b in zip(section,section[1:]):
        x,z = a
        u,v = b
        bowl.rings([[(x,y,z),(u,y,v),(.94*u,y,v+.074),(.94*x,y,z+.074)] for y in (-END,END)],'pearl')
    for side in (-1,1):
        bowl.box((side*1.708,0,.19),(.135,2*END,.126),'rim')
        bowl.box((side*1.746,0,.044),(.043,2*END,.119),'petrol')
        for j in range(-7,8):
            y = j*.779
            bits.box((side*1.755,y,-.146),(.04,.058,.516),'steel')
            bits.rod((side*1.71,y,.23),(side*1.71,y,.599),.019,'shadow')
        for z in (.44,.604):
            bits.rod((side*1.71,-5.47,z),(side*1.71,5.47,z),.019,'rim')
        for j in range(8):
            y = -4.8+j*1.39
            bits.box((side*1.427,y,.011),(.026,.344,.009),'spray',(0,0,.16*side))
        y = side*5.84
        arc(bits,(0,y,OFFSET),1.839,1.957,.51,'shadow')
        arc(bits,(0,y+side*.29,OFFSET),1.858,1.944,.091,'brass')
        bits.box((0,y,-.997),(2.46,.41,.155),'shadow')
    bowl.make(label+' | pressed shell',root,.015)
    bits.make(label+' | railings and trunnions',root)
    solid(label+' | canal water',(0,0,-.33),(3.31,2*END,.66),'pool',root,.012)
    solid(label+' | lower end',(0,-END+.061,-.421),(3.36,.121,1.16),'petrol',root,.035)
    solid(label+' | lower lip',(0,-END+.063,.17),(3.36,.127,.081),'rim',root,.018)
    gate = group(label+' | upper gate',root,(0,END-.06,0))
    solid(label+' | seal',(0,0,-.254),(3.33,.12,1.574),'petrol',gate,.023)
    solid('Gate crown' if label=='Loaded' else 'Return sill',(0,0,.57),(3.29,.159,.133),'lemon',gate,.02)
    return root,gate


def gear(parent,z,n,r,bore,key,spokes):
    g = group('Synchronizer',parent,(0,-7.88,z))
    b = Batch()
    arc(b,(0,0,0),bore,r-.08,.22,key,count=120)
    arc(b,(0,-.126,0),bore+.035,bore+.086,.043,'rim')
    for i in range(n):
        a = i*tau/n
        points = [(d*sin(a+u*tau/n),d*cos(a+u*tau/n))
                  for d,u in ((r-.096,-.327),(r+.079,-.148),(r+.079,.148),(r-.096,.327))]
        plate(b,points,0,.217,key)
    if spokes:
        b.rod((0,-.16,0),(0,.13,0),bore*.424,'shadow',48)
        for i in range(6):
            a = i*pi/3
            b.box((bore*.617*sin(a),0,bore*.617*cos(a)),(.19,.15,.88*bore),key,(0,a,0))
        b.rod((0,-.19,0),(0,-.153,0),bore*.245,'brass',36)
    b.box((0,-.143,(bore+r)/2),(.246,.064,r-bore-.07),'shadow' if n==30 else 'lemon')
    b.make('Cut teeth and index',g,.006)
    return g


def machine():
    rotor = group('Twin rotating arms',loc=(0,0,H))
    b = Batch()
    b.rod((0,-6.85,0),(0,6.85,0),.842,'pearl',72)
    for s in (-1,1):
        blades(rotor,5.84*s,s)
        b.rod((0,5.17*s,0),(0,6.36*s,0),1.309,'shadow',80)
        b.rod((0,6.36*s,0),(0,6.43*s,0),1.18,'rim',80)
        for y in (1.3,4.84):
            b.rod((0,s*y,0),(0,s*(y+.113),0),.885,'rivet',64)
    b.make('Axle barrel',rotor,.026)
    loaded,gate = trough('Loaded')
    other,_ = trough('Return')
    boat = launch('Red',loaded)
    diagram = group('Exposed gearing',rotor)
    gears = [gear(diagram,i*R/2,30 if i%2 else 60,1.1 if i%2 else 2.2,
                  .68 if i%2 else 1.82,'brass' if i%2 else 'petrol',abs(i)<2)
             for i in range(-2,3)]
    return dict(rotor=rotor, tanks=(loaded,other), gate=gate, boat=boat, gears=gears, diagram=diagram)
