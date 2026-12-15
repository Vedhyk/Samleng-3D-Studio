"""The car, suspended stack, bell cart and gearless traction assembly."""
from math import cos, sin, pi, tau
from engine.mesh import Batch, solid, group
from engine.mesh import arc, line, plate
from lift_power_hotel import AXLE, HIGH, R, letters

TIE = 1.59
FLOOR = -1.06
GROOVES = (-.225,0,.225)


def car():
    root = group('Panoramic elevator',loc=(-R,0,0))
    b = Batch()
    b.box((0,.83,0),(2.07,.14,2.32),'deep')
    for i in range(-3,4):
        b.box((i*.274,.745,0),(.26,.057,2.16),'cream')
    b.box((0,.68,.27),(1.34,.09,1.37),'brass')
    b.box((0,.625,.27),(1.24,.067,1.28),'deep')
    for r in (.24,.36,.48):
        arc(b,(0,.571,.27),r-.014,r,.035,'gold',count=48)
    for i in range(8):
        a = tau*i/8
        b.box((.21*sin(a),.545,.27+.21*cos(a)),(.039,.035,.4),'gold',(0,a,0))
    for side in (-1,1):
        x = side*1.013
        b.box((x,0,0),(.146,1.83,2.46),'jade')
        b.box((x*.914,0,-.1),(.054,1.53,2.04),'gold')
        b.box((x,-.924,0),(.174,.16,2.31),'jade')
        b.box((x,-1.016,0),(.043,.041,2.29),'ice')
        b.box((x*.86,-.89,0),(.095,.12,2.21),'brass')
        b.box((x*.78,.6,-.38),(.068,.24,.08),'brass')
        for z in (-.94,.94):
            b.box((side*1.117,.45,z),(.132,.37,.22),'iron')
    b.rod((-.88,.594,-.38),(.88,.594,-.38),.04,'gold',16)
    b.box((0,0,-1.16),(2.18,1.84,.17),'deep')
    b.box((0,0,FLOOR-.025),(1.91,1.83,.05),'cream')
    b.box((0,0,1.18),(2.16,1.84,.19),'jade')
    b.box((0,0,1.068),(1.62,1.27,.06),'ivory')
    for z in (-1.286,1.286):
        b.box((0,0,z),(2.28,1.94,.088),'gold')
        b.box((0,-.995,z),(2.18,.052,.04),'ivory')
    b.box((0,-.96,1.134),(2.22,.153,.279),'jade')
    b.box((0,-1.047,1.134),(.619,.042,.244),'ink')
    for side in (-1,1):
        for z in (1.13,-1.16):
            for x in (.87,.96):
                b.rod((x*side,-1.023,z),(x*side,-1.055,z),.023,'gold')
    b.make('Turquoise observation car',root,.014)
    solid('Cab sill',(0,-.964,-1.164),(2.2,.132,.187),'jade',root,.027)
    arrow = Batch()
    for side in (-1,1):
        arrow.box((side*.066,0,0),(.187,.04,.053),'ice',(0,side*.64,0))
    signal = arrow.make('Direction',root,.006,(0,-1.085,1.134))
    return root,signal


def stack():
    root = group('Suspended counterweight',loc=(R,0,0))
    b = Batch()
    for side in (-1,1):
        b.box((side*.693,0,0),(.103,.87,2.51),'rust')
        b.box((side*.68,-.45,0),(.062,.055,2.37),'gold')
        for z in (-1,1):
            b.box((side*.764,.4,z),(.135,.234,.293),'iron')
        b.box((0,0,side*1.231),(1.57,.99,.178),'rust')
        b.box((0,-.514,side*1.231),(1.55,.05,.043),'ivory')
        for x in (-.64,.64):
            z = side*1.23
            b.rod((x,-.514,z),(x,-.566,z),.061,'chrome',6)
    for i in range(-3,4):
        if i:
            b.box((0,0,.327*i),(1.29,.87,.302),'red')
            b.box((0,-.45,.327*i+.104),(1.17,.039,.023),'amber')
    b.make('Weight cage',root,.011)
    solid('Coral ingot',(0,0,0),(1.29,.91,.304),'red',root,.029)
    return root


def suspension(carrier):
    b = Batch()
    b.box((0,0,1.38),(.86,.86,.116),'iron')
    for y in GROOVES:
        b.rod((0,y,1.41),(0,y,TIE),.094,'gold',6,.06)
    b.make('Rope sockets',carrier,.009)


def traction():
    fixed = Batch()
    fixed.box((0,1.04,AXLE),(3.38,.4,2.79),'ink')
    fixed.rod((0,.37,AXLE),(0,1.06,AXLE),1.20,'deep',72)
    for i in range(36):
        a = tau*i/36
        fixed.box((1.21*sin(a),.67,AXLE+1.21*cos(a)),(.074,.56,.202),'jade',(0,a,0))
    fixed.rod((0,-.39,AXLE),(0,.55,AXLE),.253,'iron',48)
    fixed.make('Motor stator and mounting bed',bevel=.012)
    rotor = group('Motor shaft',loc=(0,0,AXLE))
    b = Batch()
    arc(b,(0,0,0),.995,R-.047,.672,'iron')
    for y in (-.327,-.111,.111,.327):
        arc(b,(0,y,0),1.016,R+.009,.069,'chrome')
    arc(b,(0,-.377,0),.986,1.236,.10,'gold')
    arc(b,(0,-.435,0),1.082,1.134,.034,'brass')
    arc(b,(0,-.438,0),1.194,1.215,.038,'ivory')
    for i in range(6):
        a = tau*i/6
        x,z = sin(a),cos(a)
        b.box((.661*x,-.189,.661*z),(.227,.398,.806),'gold',(0,a,0))
        b.box((.69*x,-.4,.69*z),(.088,.047,.51),'ivory' if not i else 'brass',(0,a,0))
        b.rod((1.11*x,-.452,1.11*z),(1.11*x,-.502,1.11*z),.046,'iron',6)
    arc(b,(0,-.502,0),.985,1.23,.051,'red',-.26,.26,20)
    b.rod((0,-.504,0),(0,.1,0),.409,'brass',48)
    b.rod((0,-.539,0),(0,-.503,0),.337,'ink',48)
    b.rod((0,-.587,0),(0,-.517,0),.227,'gold',8)
    b.make('Indexed traction sheave',rotor,.008)
    wrap = Batch()
    legs = Batch()
    for y in GROOVES:
        arc(wrap,(0,y,AXLE),R-.048,R+.048,.11,'chrome',-pi/2,pi/2,80)
        legs.box((0,y,-.5),(.096,.11,1),'chrome')
    wrap.make('Wrap across the crown')
    ropes = [legs.make('Vertical rope set',loc=(x,0,AXLE)) for x in (-R,R)]
    # Luminous witness bands are fixed to material points along the moving ropes.
    marks = [solid('Rope witness', (0,0,0),(.115,.135,.17),'ivory',bevel=.01) for i in range(12)]
    return rotor,ropes,marks


def trolley(carrier):
    deck = Batch()
    deck.box((-R,-2.42,HIGH+FLOOR-.109),(3.53,2.95,.218),'cream')
    deck.box((-R,-2.42,HIGH+FLOOR-.006),(1.82,2.94,.018),'berry')
    for side in (-1,1):
        deck.box((-R+side*.84,-2.42,HIGH+FLOOR+.006),(.044,2.95,.009),'gold')
    landing = deck.make('Landing in loading section')
    root = group('Bell cart',carrier,(0,0,FLOOR))
    b = Batch()
    wheels = []
    for side in (-1,1):
        x = side*.645
        for y in (-.46,.46):
            hub = Batch()
            hub.rod((-.063,0,0),(.063,0,0),.105,'ink',24)
            hub.rod((-.072,0,0),(.072,0,0),.055,'gold',12)
            hub.rod((-.074,0,.036),(.074,0,.036),.011,'ink')
            wheels.append(hub.make('Rubber caster',root,0,(x,y,.105)))
            b.box((x,y,.21),(.058,.09,.139),'chrome')
        for y in (-.48,.48):
            b.rod((side*.735,y,.234),(side*.735,y,1.557),.039,'gold',16)
    for y in (-.48,.48):
        pts = [(.735*cos(pi*i/28),y,1.557+.39*sin(pi*i/28)) for i in range(29)]
        line(b,pts,.039,'gold')
    b.rod((0,-.48,1.949),(0,.48,1.949),.046,'gold')
    b.rod((0,0,1.95),(0,0,2.041),.075,'gold',16,.044)
    b.box((0,0,.26),(1.57,1.17,.124),'brass')
    b.box((0,0,.317),(1.51,1.12,.052),'rust')
    b.make('Bell cart hoop and deck',root,.007)
    for i,key in enumerate(('berry','blue','leather','jade','blue','berry')):
        x = -.339 if i%2==0 else .339
        z = .553+.42*(i//2)
        solid('Steamer trunk',(x,0,z),(.66,.822,.42),key,root,.054)
        d = Batch()
        for side in (-1,1):
            d.box((x+.213*side,0,z),(.05,.844,.429),'gold')
        d.box((x,-.425,z),(.184,.045,.067),'ink')
        d.box((x,-.451,z),(.135,.024,.037),'cream')
        d.make('Leather straps',root,.009)
    solid('Trunk band',(0,-.594,.257),(1.456,.033,.083),'gold',root,.01)
    return root,wheels,landing
