"""Shot coordinates. World X follows traffic, negative Y follows sailing."""
from math import pi,cos,sin,atan
from lake_site import depression
from lookdev import product_camera


def ramp(f,a,b):
    return max(0,min(1,(f-a)/(b-a)))


def ease(f,a,b):
    t=ramp(f,a,b)
    return t*t*(3-2*t)


def camera(s,f,x,y):
    if f<=120:
        t=ease(f,28,120)
        eye=(-4-9*t,-41,3+10*t)
        aim=(0,0,.25)
        width=22+9*t
    elif f<=240:
        t=ramp(f,121,240)
        eye=(-21+t*17,-38+t*14,48+19*t)
        aim=(0,0,0)
        width=50+8*t
    elif f<=420:
        t=ease(f,241,413)
        eye=(11+16*t,46-12*t,15-8*t)
        aim=(0,14-6*t,4.6)
        width=35-8*t
    elif f<=600:
        t=ease(f,421,600)
        eye=(19-17*t,-45,24-9*t)
        aim=(-2,1,8.2)
        width=43-2*t
    elif f<=810:
        t=ease(f,601,810)
        eye=(-15*(1-t),-74,17-12*t)
        aim=(0,0,-2.6)
        width=65-29*t
    elif f<=960:
        t=ease(f,811,937)
        eye=(12-9*t,-51,13-10*t)
        aim=(0,0,-.9)
        width=35-5*t
    elif f<=1110:
        t=ease(f,961,1110)
        eye=(-6-9*t,-38,4+12*t)
        aim=(0,0,-1.75)
        width=26+6*t
    elif f<=1290:
        t=ramp(f,1111,1290)
        eye=(-12+10*t,y-14,24+t*11)
        aim=(0,y*.74,1.4)
        width=23+11*t
    elif f<=1440:
        t=ramp(f,1291,1440)
        eye=(x-8,-1.26,-4.36+1.55*(1-ease(f,1291,1330)))
        aim=(x+7,-1.55,-5.34+t)
        width=13.5
    elif f<=1590:
        t=ease(f,1441,1590)
        eye=(75-49*t,-25+12*t,28+45*t)
        aim=(105-53*t,0,0)
        width=38+68*t
    elif f<=1770:
        t=ease(f,1591,1640)
        eye=(7-7*t,-50,6-5*t)
        aim=(0,0,.56)
        width=30-6*t
    else:
        t=ease(f,1771,1920)
        eye=(-16-9*t,-33+t*20,21+49*t)
        aim=(0,-4,1.8)
        width=28+31*t
    product_camera(s,eye,aim,width)


def pose(s,rig,f,e):
    section=f<=120 or 601<=f<=1110 or 1591<=f<=1770
    trial=241<=f<=600
    building=601<=f<=1110
    def show(obj,on):
        obj.location.z=0 if on else -550
    show(rig['trial'],trial)
    show(rig['frame'],not trial)
    show(rig['near'],not trial and not section)
    show(rig['scape'],not trial and not section)
    show(rig['front'],not section)
    show(rig['road'],not trial)
    dip=ease(f,e['lower'],805) if building else 1
    rig['key'].value=dip
    show(rig['formation'][0],not trial)
    rig['formation'][1].value=dip
    rig['launch'].location=(105,10-.19*(f-1441),0 if 1441<=f<=1590 else -550)
    rig['leaf'].rotation_euler.y=-1.43*ease(f,e['open'],e['raised'])
    rig['tray'].location.z=(-550 if trial or 601<=f<811 else
                            12*(1-ease(f,e['channel'],e['seat'])) if building else 0)
    h=ease(f,e['fill'],e['level']) if building else 1
    water=rig['water']
    water.scale.z=max(.0001,h)
    water.location.z=-2.35 if h and not trial else -550
    show(rig['pool'],trial)
    if f<=120:
        x=.24*(f-e['meet'])
        y=1.65-1.31*(f-e['meet'])/45 if f>=22 else 1.65+(22-f)*.21
    elif f<=240:
        x=-27+.46*(f-121)
        y=15-.175*(f-121)
    elif trial:
        x=-27+12*ease(f,241,398)
        y=26-14*ease(f,241,390)-.222*max(0,f-493)
    elif building:
        x=-27+.225*(f-601)
        y=30
    elif f<=1290:
        x=-35+.41*(f-1111)
        y=20-.183*(f-1111)
    elif f<=1440:
        x=-23+.233*(f-1291)
        y=9-.13*(f-1291)
    elif f<=1590:
        x=-47+.49*(f-1441)
        y=15-.149*(f-1441)
    elif f<=1770:
        x=.163*(f-e['passage'])
        y=1.65-.028*(f-e['passage'])
    else:
        x=-17+.31*(f-1771)
        y=6-.174*(f-1771)
    boat=rig['boat']
    boat.location=(0,y,-550 if building else 0)
    rig['wake'].hide_render=(trial and 375<=f<494)
    for i,c in enumerate(rig['cars']):
        sign=1 if i%2==0 else -1
        cx=x if i==0 else ((x+19*i+18)%132-66)*sign
        if trial:
            cx=x-7*(i//2) if sign==1 else -x+7*(i//2)
        z=3.9 if trial else 1.234-8.8*depression(cx)*dip
        slope=0 if trial else 4.4*dip*(depression(cx-1)-depression(cx+1))
        c.location=(cx,-1.79*sign,-550 if (building and f>810) or (section and i!=0) else z)
        c.rotation_euler=(0,-sign*atan(slope),0 if sign>0 else pi)
    if f in (e['meet'],e['passage']):
        car=rig['cars'][0]
        assert abs(car.location.x-boat.location.x)<.05 and abs(car.location.y-y)<4.6
        assert car.location.z+1.7 < -3.35 < -2.35 < -1.5
        assert abs(rig['tray'].location.z)<.001 and h==1
    if trial and y<10 and abs(rig['leaf'].rotation_euler.y)<1.4:
        raise ValueError('Mast approached before opening')
    if 1291<=f<=1440:
        # The trailing car is outside the chase camera's field of view.
        rig['cars'][2].location.z=-550

    if 1441<=f<=1590:
        rig['cars'][5].location=(126-.195*(f-1441),1.85,4.11)
    for i,rotor in enumerate(rig['rotors']):
        rotor.rotation_euler.y=f*.017+i*1.4
    camera(s,f,x,y)
