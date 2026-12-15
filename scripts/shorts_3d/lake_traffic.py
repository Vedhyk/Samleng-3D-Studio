"""Small cruiser and road traffic in metres."""
from math import pi,sin,cos,tau
from engine.mesh import Batch, solid, group


def car(paint):
    root=group('Hatchback '+paint)
    solid('Door',(0,-.915,.697),(1.54,.028,.46),paint,root,.012)
    solid('Coachwork',(0,0,.7),(4.34,1.82,.81),paint,root,.23)
    b=Batch()
    def rim(z,w,x,l):
        return [(x+dx*l/2,dy*w,z) for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    b.rings([rim(1.035,.84,-.12,3.56),rim(1.60,.68,-.28,2.04)],'glass')
    b.make('Glazing',root,.055)
    solid('Roof',(-.28,0,1.606),(2.05,1.39,.097),paint,root,.046)
    b=Batch()
    for sign in (-1,1):
        for x,top in [(-1.85,-1.26),(-.23,-.21),(1.6,.72)]:
            b.rod((x,sign*.824,1.05),(top,sign*.68,1.61),.055,paint if x!=-.23 else 'ink',8)
        b.box((.99,sign*.963,1.08),(.22,.25,.132),paint)
        b.box((0,sign*.91,.39),(2.36,.04,.124),'ink')
        for x in [-.51,.46]:
            b.box((x,sign*.915,.89),(.21,.037,.042),'steel')
        for x in [-1.35,1.35]:
            def wheel(a,d,r,k):
                b.rod((x,sign*a,.374),(x,sign*d,.374),r,k,24)
            wheel(.725,.983,.374,'tyre')
            wheel(.984,.997,.251,'steel')
            wheel(.998,1,.198,'ink')
            wheel(1,1.02,.075,'white')
            for i in range(5):
                t=tau*i/5
                b.rod((x,sign*1.006,.374),(x+.2*cos(t),sign*1.006,.374+.2*sin(t)),.028,'steel',6)
        b.box((2.14,sign*.585,.806),(.097,.443,.157),'lamp')
        b.box((-2.14,sign*.565,.79),(.098,.48,.182),'brake')
        b.box((sign*2.169,0,.61),(.022,.482,.128),'cream')
    b.box((2.164,0,.48),(.052,1.26,.16),'ink')
    b.box((-2.157,0,.43),(.052,1.56,.11),'ink')
    b.make('Road trim',root)
    return root


def yacht():
    boat=group('Sloop')
    b=Batch()
    def hull(z,w):
        half=[(0,-5.1),(.61,-3.8),(.93,-2.1),(1,-.1),(.97,2.4),(.83,4.2)]
        return [(x*w,y,z) for x,y in half]+[(-x*w,y,z) for x,y in half[:0:-1]]
    for lo,hi,a,c,key in [(-.65,-.09,.93,1.42,'ink'),(-.09,.22,1.42,1.53,'blue'),
                          (.22,.84,1.53,1.65,'white'),(.84,.93,1.65,1.65,'wood')]:
        b.rings([hull(lo,a),hull(hi,c)],key)
    b.box((0,0,-.95),(.19,2.1,.88),'ink')
    b.rod((0,-.82,-1.35),(0,1,-1.35),.15,'steel')
    for sign in [-1,1]:
        side=[(sign*x,y,z) for x,y,z in hull(.93,1.61)[:6]]
        for a,c in zip(side,side[1:]):
            b.rod(a,(*a[:2],1.46),.026,'steel')
            b.rod((*a[:2],1.46),(*c[:2],1.46),.023,'white')
        for i in range(3):
            b.box((sign*1.016,-1+i*.78,1.245),(.035,.51,.28),'glass')
    b.rod((0,-.56,.95),(0,-.56,12.4),.093,'white',12,.061)
    b.rod((0,-.56,2.05),(3.86,1.78,2.05),.071,'steel')
    b.rod((0,-5.1,.94),(0,-.56,12.24),.026,'white')
    b.rod((0,4.13,.95),(0,-.56,12.24),.021,'steel')
    b.poly([(0,-.56,12.38),(1.39,-.08,12.21),(0,-.56,11.9)],[(0,1,2)],'orange')
    b.make('Rigging and hull',boat)
    solid('Cabin',(0,-.09,1.181),(2.02,3.68,.54),'white',boat,.117)
    solid('Hatch',(0,.36,1.475),(1.3,1.19,.086),'glass',boat,.034)
    b=Batch()
    for side in (1,-1):
        def point(u,t):
            w=(1-t)*u
            if side==1:
                return (.08+3.78*w,-.56+2.3*w-1.85*w*(1-u),2.16+9.61*t)
            return (-.12-2.66*w,-4.83+4.27*t+2.8*w-.88*w*(1-u),1.58+9.82*t+.48*w)
        for i in range(14):
            for j in range(10):
                pts=[point((j+a)/10,(i+c)/14) for a,c in [(0,0),(1,0),(1,1),(0,1)]]
                color=('white' if i in [2,10] else 'sail') if side==1 else ('orange' if i==2 else 'white')
                b.poly(pts,[(0,1,2,3)],color)
            b.rod(point(0,i/14),point(1,i/14),.013,'cream')
    b.make('Stitched canvas',boat)
    b=Batch()
    b.rod((.64,2.93,.95),(.64,2.93,1.40),.065,'steel')
    for j in range(16):
        a=tau*j/16
        c=tau*(j+1)/16
        b.rod((.64+.28*sin(a),2.93,1.57+.28*cos(a)),(.64+.28*sin(c),2.93,1.57+.28*cos(c)),.022,'ink',6)
    for side in (-1,1):
        x=.64+side*.14
        b.rod((x,3.46,1.52),(x,3.29,.95),.095,'ink')
        b.rod((x,3.36,1.96),(x+side*.07,2.95,1.71),.071,'cream')
    b.rod((.64,3.45,1.45),(.64,3.39,2.04),.217,'orange',10,.275)
    b.rod((.64,3.38,2.04),(.64,3.34,2.41),.171,'wood',12)
    b.rod((.64,3.35,2.31),(.64,3.35,2.49),.214,'blue',12,.151)
    b.box((.64,3.15,2.334),(.32,.23,.04),'blue')
    b.make('Skipper and helm',boat)
    b=Batch()
    for sign in (-1,1):
        for i in range(3):
            strip=[]
            for j in range(31):
                x=sign*(1.46+j*.123+i*.15+.055*sin(j*1.7))
                y=-1+j*.53+i*1.15
                w=.17*(1-j/31)*(.76+.24*cos(j*3+i))
                strip.extend([(x-w,y,.04),(x+w,y,.04)])
            b.poly(strip,[(i,i+1,i+3,i+2) for i in range(0,60,2)],'white' if i==0 else 'mint')
    return boat,b.make('Bow wake',boat)
