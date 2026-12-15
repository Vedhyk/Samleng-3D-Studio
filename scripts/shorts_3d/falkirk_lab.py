"""Schematic overflow section and two identical tanks on an equal-arm balance."""
from math import pi, sin, cos, tau, sqrt
from engine.mesh import Batch, group, solid
from engine.mesh import arc, plate
from engine.camera import ease, progress
from falkirk_boat import launch, DRAFT, displacement

BENCH = (220,0,25)
SCALE = (275,0,25)
CUP = 6.67
AREA = 2.12*1.45
BOTTOM = -3.35
ARM = 5.39


def background(root,width):
    solid('Navy cyclorama',(0,6,0),(width,1,65),'bench',root)
    b = Batch()
    for i in range(-19,20):
        b.box((i,5.488,0),(.013,.017,47),'slate')
        b.box((0,5.487,i),(39,.018,.013),'slate')
    b.make('Faint drafting grid',root)


def tank(parent, name, spout=False):
    root = group(name,parent)
    solid(name+' | section water',(0,.649,-.893),(9.4,1.338,1.786),'section',root,.023)
    solid(name+' | foot',(0,.01,-1.922),(9.8,2.67,.288),'shadow',root,.067)
    solid(name+' | sole',(0,.085,-2.106),(9.41,2.42,.143),'brass',root,.015)
    solid(name+' brass shoe',(0,-1.226,-2.106),(9.41,.198,.143),'brass',root,.012)
    b = Batch()
    for side in (-1,1):
        x = 4.799*side
        b.box((x,0,-.902),(.204,2.64,1.806),'pearl')
        b.box((x,-1.334,-.897),(.157,.046,1.801),'petrol')
        b.box((x,0,.005),(.251,2.683,.064),'brass')
        b.box((3.45*side,-.035,-.034),(2.45,.06,.057),'spray')
        for j in range(7):
            w = .44 if j%2==0 else .23
            b.box((side*(4.68-w/2),-.051,-.224*(j+1)),(w,.069,.043),'white')
    if spout:
        b.box((5.196,.19,-.095),(.83,.92,.131),'rim')
        for y in (-.29,.67):
            b.box((5.206,y,.012),(.85,.067,.23),'brass')
    b.make(name+' | section edges and gauge',root,.012)
    return root


def experiment():
    root = group('Overflow apparatus',loc=BENCH)
    background(root,35)
    model = tank(root,'Model tank',True)
    boat = launch('Model',model,True)
    boat.rotation_euler.z = -pi/2
    b = Batch()
    b.box((0,0,-3.423),(8.9,2.4,.244),'petrol')
    for x in (-3.29,3.29):
        b.box((x,0,-2.731),(.584,1.89,1.118),'steel')
        b.box((x,0,-3.22),(1.03,2.1,.188),'brass')
    for side in (-1,1):
        x = CUP+side*1.118
        b.box((x,0,BOTTOM+1.282),(.116,1.66,2.565),'rim')
        b.box((x,0,BOTTOM+2.552),(.174,1.773,.089),'butter')
    b.box((CUP,0,BOTTOM-.095),(2.399,1.74,.19),'pearl')
    for j in range(1,10):
        w = .35 if j%2==0 else .201
        b.box((CUP+1.058-w/2,-.748,BOTTOM+j*.249),(w,.043,.038),'butter')
    b.make('Separate calibrated catch cup',root,.018)
    solid('Worktop',(1,0,-3.746),(19,7,.4),'slate',root,.082)
    water = solid('Collected water',(CUP,0,BOTTOM),(2.12,1.45,1),'section',root)
    jet = Batch()
    for j in range(36):
        jet.rod((0,0,0),(0,0,1),1,'section',10)
    flow = jet.make('Discharge',root)
    beads = []
    for i in range(12):
        b = Batch()
        b.rod((0,0,-.06),(0,0,.06),.047,'spray',8,.029)
        beads.append(b.make('Splash',root))
    return dict(model=boat, cup=water, flow=flow, beads=beads)


def comparison():
    root = group('Balance apparatus',loc=SCALE)
    background(root,46)
    pans = []
    b = Batch()
    for sign,label in ((-1,'Left'),(1,'Right')):
        x = sign*ARM
        t = tank(root,label)
        if sign<0:
            boat = launch('Reference',t,True)
            boat.rotation_euler.z = -pi/2
        pans.append(t)
        b.box((x,0,-2.32),(10.024,2.97,.286),'pearl')
        b.box((x,0,-2.506),(9.65,2.898,.108),'petrol')
        b.box((x,0,-2.998),(.831,1.27,.986),'brass')
        b.rod((x,-.781,-3.393),(x,.781,-3.393),.442,'shadow',40)
        b.rod((x,-.891,-3.393),(x,-.781,-3.393),.246,'brass',40)
    b.box((0,0,-3.393),(2*ARM,.911,.533),'brass')
    b.box((0,-.461,-3.393),(2*ARM,.081,.114),'butter')
    b.box((0,0,-6.62),(8.4,3.65,.562),'petrol')
    b.box((0,0,-6.266),(7.7,3.29,.183),'rim')
    plate(b,[(-2.07,-6.21),(-.51,-3.3),(.51,-3.3),(2.07,-6.21)],.92,.73,'pearl')
    b.rod((0,-1.02,-3.393),(0,1.31,-3.393),.71,'shadow',56)
    b.rod((0,-1.136,-3.393),(0,-1.02,-3.393),.542,'brass',56)
    b.rod((0,-1.21,-3.393),(0,-1.13,-3.393),.24,'rim',40)
    arc(b,(0,-1.07,-3.393),1.84,2.21,.144,'pearl',pi-.83,pi+.83,54)
    for i in range(-6,7):
        a = i*.124
        b.box((2.03*sin(a),-1.155,-3.393-2.03*cos(a)),(.047,.047,.275),
              'petrol' if i else 'green',(0,-a,0))
    plate(b,[(-.176,-3.77),(.176,-3.77),(0,-5.39)],-1.231,.081,'cabin')
    b.make('Equal-arm beam and centered index',root,.018)
    solid('Pedestal table',(0,0,-7.2),(33,9,.6),'slate',root,.103)
    datum = group('Waterline comparison',root)
    stripes = Batch()
    for j in range(-24,25):
        stripes.box((j*.42,0,0),(.29,.075,.097),'shadow')
    stripes.make('Matched waterlines',datum)
    return pans,datum


def liquid(rig,f,e,draft):
    # Water still in flight is excluded from the reading until its arrival.
    deposited = displacement(DRAFT*ease(f-13,e['touch'],e['float']))
    level = max(.0001,deposited/AREA)
    water = rig['cup']
    water.scale.z = level
    water.location.z = BOTTOM+level/2
    flow = rig['flow']
    verts = []
    for i in range(36):
        for j in (i,i+1):
            t = j/36
            age = f-13*t
            q = progress(age,e['touch'],e['float'])
            radius = .16*sqrt(4*q*(1-q))*(1+.091*sin(t*38-f*.52))
            x = 4.72+1.91*t
            z = .063+(BOTTOM+level-.063)*max(0,(t-.39)/.61)**2
            for k in range(10):
                a = tau*k/10
                verts.extend((x+radius*sin(a)*t,.19+radius*cos(a)*1.52,z+radius*sin(a)*(1-t)))
    flow.data.vertices.foreach_set('co',verts)
    flow.data.update()
    flow.hide_render = not e['touch']<f<e['lastDrop']
    for i,bead in enumerate(rig['beads']):
        t = ((f+i*5)%19)/19
        bead.location = (CUP+cos(5*i)*.74*t,.19+sin(5*i)*.42*t,BOTTOM+level+1.25*t*(1-t))
        bead.hide_render = not e['touch']+13 < f < e['lastDrop']
    if f>=e['lastDrop']:
        assert abs(level*AREA-displacement(draft)) < .0001


def pose_lab(rig,f,e):
    draft = DRAFT*ease(f,e['touch'],e['float'])
    rig['model'].location.z = DRAFT+2.19*(1-ease(f,e['lower'],e['touch']))-draft
    liquid(rig,f,e,draft)
    g = ease(f,e['seat'],e['seat']+48)
    rig['datum'].scale.x = max(.0001,g)
    rig['datum'].location = (0,-1.419,.014)
    rig['datum'].children[0].hide_render = g==0
    for sign,t in zip((-1,1),rig['pans']):
        t.location = (sign*ARM,0,1.98*(1-ease(f,e['weigh']+8,e['seat'])))
    if f>=e['seat']:
        for t in rig['pans']:
            assert abs(t.location.z-2.1775-(-2.32+.143))<.001
