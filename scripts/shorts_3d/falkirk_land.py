"""The upper reach and the bowl of hills around the lower basin."""
from math import pi, sin, cos, tau
from random import Random
from engine.mesh import Batch, solid, group
from falkirk_art import R, H, END
from engine.mesh import arc, curve, line, plate


def supports():
    piers, steel = Batch(), Batch()
    for side in (-1,1):
        y = side*6.94
        for d in (-1,1):
            outer = curve((3.44,-.38),(3.19,2.02),(1.25,4.25),(1.08,H))
            inner = curve((.08,H-.39),(.2,4.53),(2.26,3.47),(2.13,-.38))
            plate(piers,[(d*x,z) for x,z in outer+inner],y,.91,'stone')
            piers.box((2.8*d,y,.087),(1.59,1.39,.437),'concrete')
            line(steel,[(d*x,y+side*.469,z) for x,z in outer],.058,'rim')
        steel.rod((0,y-.521,H),(0,y+.521,H),1.186,'rivet',72)
        steel.rod((0,y+.525*side,H),(0,y+.63*side,H),1.034,'petrol',72)
        arc(steel,(0,y+.663*side,H),.872,.954,.08,'rim')
        for i in range(20):
            a = tau*i/20
            x,z = .787*sin(a),H+.787*cos(a)
            steel.rod((x,y+.628*side,z),(x,y+.688*side,z),.041,'brass',8)
        steel.rod((0,y+.624*side,H),(0,y+.693*side,H),.46,'shadow',48)
        steel.rod((0,y+.687*side,H),(0,y+.727*side,H),.38,'steel',48)
    for y in [7.38,14.85,22.32,29.79,37.26,44.73,52.2,59.67,67.14]:
        top = 2*R-.787
        if y==7.38:
            piers.box((0,y,H+2.5),(1.92,1.22,5.21),'stone')
        else:
            for d in (-1,1):
                outer = curve((d*2.25,-.5),(d*.73,4.6),(d*.77,9.26),(d*2.371,top))
                inner = curve((d*1.26,top),(d*.07,9.85),(d*.19,3.84),(d*1.135,-.5))
                plate(piers,outer+inner,y,1.145,'stone')
                piers.box((d*1.645,y,.15),(1.63,1.62,.5),'concrete')
        piers.box((0,y,top-.18),(4.92,1.33,.51),'concrete')
        piers.box((0,y,top+.094),(4.81,1.22,.145),'shadow')
        for d in (-1,1):
            piers.box((d*2.29,y,2*R+.131),(.27,.419,.719),'rim')
        arc(piers,(0,y,2*R+.392),2.133,2.417,.425,'pearl',-pi/2,pi/2,56)
        arc(steel,(0,y,2*R+.392),2.409,2.463,.432,'petrol',-pi/2,pi/2,56)
    piers.make('Splayed supports and overarches',bevel=.025)
    steel.make('Axle caps and aqueduct ribs')


def aqueduct():
    supports()
    z = R*2
    b = Batch()
    length = 74
    y = END+length/2
    # Leave space below the hull and a pocket for the vertical canal gate.
    solid('Aqueduct bed',(0,y+.075,z-.767),(4.61,length-.15,.264),'stone',bevel=.018)
    solid('High water',(0,y,z-.3175),(3.388,length,.635),'pool')
    for side in (-1,1):
        b.box((side*2.015,y,z-.224),(.645,length,.91),'pearl')
        b.box((side*2.34,y,z-.219),(.042,length,.174),'petrol')
        b.box((side*1.737,y,z+.224),(.14,length,.068),'rim')
        for i in range(73):
            b.rod((2.17*side,END+i,z+.227),(2.17*side,END+i,z+.64),.024,'shadow')
        for dz in (.405,.64):
            b.rod((2.17*side,END,z+dz),(2.17*side,END+length,z+dz),.027,'rim')
        for i in range(19):
            b.box((1.44*side,END+.45+i*1.681,z+.005),(.036,.53,.009),'spray')
    b.make('Upper canal and parapet',bevel=.009)
    seal = group('Aqueduct seal',loc=(0,END+.063,z))
    solid('Canal stop',(0,0,-.228),(3.375,.117,1.044),'shadow',seal,.025)
    return seal


def ground(r,a):
    skirt = min(1,max(0,(r-25)/30))
    return .42 + skirt*(4.1+2.92*sin(5*a+.022*r)+1.31*sin(9*a-.06*r)+.88*cos(16*a)) + max(0,r-58)*.084


def tree(b,rng,x,y,z,h):
    b.rod((x,y,z-.27),(x,y,z+h*.76),h*.058,'wood',7,h*.026)
    if rng.random()<.51:
        col = rng.choice(['fir','pine','leaf'])
        for k in range(3):
            t = z+h*(.213+.182*k)
            b.rod((x,y,t),(x,y,t+h*.447),h*(.232-.04*k),col,9,.012)
    else:
        col = rng.choice(['birch','leaf','pine','lime'])
        for j in range(3):
            u,v = x+.143*h*cos(2.1*j),y+.143*h*sin(2.1*j)
            w = z+h*(.6+.09*j)
            b.rings([[(u+s*h*cos(i*tau/8+j),v+s*h*sin(i*tau/8+j),w+dz*h)
                      for i in range(8)] for dz,s in ((-.25,.076),(-.132,.214),(.078,.247),(.242,.108))],col)


def landscape():
    rng = Random(123)
    solid('Lower basin',(0,0,-.27),(55,55,.54),'lagoon')
    b,trees = Batch(),Batch()
    # Ring-shaped quay leaves the basin open to the rotating arms.
    for r,u,z,w,key in [(23,23,.0,.29,'stone'),(23,23.39,.29,.31,'concrete'),
                         (23.39,24.8,.31,.32,'cream'),(24.8,25,.32,.42,'moss')]:
        b.rings([[(q*sin(i*tau/144),q*cos(i*tau/144),h) for i in range(144)]
                 for q,h in ((r,z),(u,w))],key,False)
    radii = [25,29,35,44,56,69,87,114,150]
    for j,(r,u) in enumerate(zip(radii,radii[1:])):
        for i in range(144):
            a,c = tau*i/144,tau*(i+1)/144
            vs = [(q*sin(t),q*cos(t),ground(q,t)) for q,t in ((r,a),(r,c),(u,c),(u,a))]
            col = 'mist' if r>=87 else 'moor' if r>=44 else 'moss'
            b.poly(vs,[(0,1,2),(0,2,3)],col)
    for i in range(680):
        a = rng.random()*tau
        r = rng.uniform(26,64)
        x,y = r*sin(a),r*cos(a)
        if abs(x)<3.3 and y>0:
            continue
        tree(trees,rng,x,y,ground(r,a)-.138,rng.uniform(1.04,3.82))
    for j in range(88):
        a = j*tau/88
        x,y = 23.213*sin(a),23.213*cos(a)
        b.rod((x,y,.31),(x,y,.53),.08,'shadow',10)
        b.rod((x,y,.507),(x,y,.567),.102,'brass',10)
    for j in range(286):
        x,y = rng.uniform(-20,20),rng.uniform(-20,20)
        if x*x+y*y>456 or abs(x)<4:
            continue
        b.box((x,y,.007),(rng.uniform(.084,.469),.019,.008),rng.choice(['petrol','pool','steel']),(0,0,.12))
    b.make('Quay, moorland and glints')
    trees.make('Birches and stands of Scots pine')
    return aqueduct()
