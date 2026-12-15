"""Painted launch with a tapered bow. Local +Y points down the upper canal."""
from math import tau
from engine.mesh import Batch, group, solid
from engine.mesh import arc

# Stations give the half-beam along the hull, shared with the overflow model.
STATIONS = [(-3.65,.47),(-3.46,.74),(-3,.85),(-2.4,.86),(1.85,.86),
            (2.59,.80),(3.08,.65),(3.56,.33),(3.87,.045)]
DRAFT = .48


def displacement(d):
    area = sum((b-a)*(u+v) for (a,u),(b,v) in zip(STATIONS,STATIONS[1:]))
    return area*d*(.68+.16*d/DRAFT)


def shell(batch,lo,hi,w0,w1,key):
    def perimeter(z,k):
        return [(w*k,y,z) for y,w in STATIONS]+[(-w*k,y,z) for y,w in reversed(STATIONS)]
    batch.rings([perimeter(lo,w0),perimeter(hi,w1)],key)


def launch(name, parent=None, model=False):
    boat = group(name,parent)
    b = Batch()
    shell(b,-DRAFT,0,.68,1,'topaz' if model else 'ink')
    shell(b,0,.33,1,1.03,'hull')
    shell(b,.33,.405,1.03,1.05,'butter')
    shell(b,.405,.48,1.05,1.06,'cabin')
    shell(b,.48,.54,1.07,1.07,'ink')
    shell(b,.54,.57,1,1,'wood')
    b.make(name+' | clinker and rubbing strip',boat,.009)
    solid(name+' | cabin', (0,-.08,.966),(1.47,5.47,.845),'cabin',boat,.072)
    solid(name+' | cornice',(0,-.08,1.39),(1.57,5.63,.122),'butter',boat,.047)
    solid(name+' | coach roof',(0,-.08,1.463),(1.62,5.67,.115),'cabin',boat,.054)
    b = Batch()
    for sign in (-1,1):
        for y in [-2.27,-1.39,-.51,.37,1.25,2.13]:
            b.box((sign*.737,y,1.095),(.043,.72,.467),'butter')
            b.box((sign*.762,y,1.095),(.021,.647,.39),'pane')
            b.box((sign*.775,y,1.172),(.012,.65,.015),'steel')
            b.box((sign*.775,y-.225,1.1),(.011,.037,.372),'bluebell')
        b.box((sign*.745,-.08,.735),(.02,5.34,.038),'brass')
        for y in (-2.42,-1.24,0,1.24,2.42):
            b.rod((sign*.61,y,1.5),(sign*.61,y,1.6),.021,'brass')
        b.rod((sign*.61,-2.5,1.6),(sign*.61,2.5,1.6),.026,'butter')
        for y in (-2.83,2.67):
            b.box((sign*.355,y,1.1),(.607,.05,.457),'butter')
            b.box((sign*.355,y+.031*sign_y(y),1.1),(.531,.03,.372),'pane')
        for y in (-3.46,3.22):
            x = sign*(.595 if y<0 else .46)
            b.rod((x,y,.565),(x,y,.948),.031,'rim')
        for y,w in ((-2.94,.808),(2.83,.699)):
            b.rod((w*sign,y,.565),(w*sign,y,.948),.028,'rim')
            end = (-3.46,.595) if y<0 else (3.22,.46)
            b.rod((w*sign,y,.948),(end[1]*sign,end[0],.948),.033,'butter')
        for y in (-2.53,1.86):
            b.rod((sign*.93,y,.22),(sign*.93,y,.575),.079,'ink',16)
            b.rod((sign*.93,y,.33),(sign*.93,y,.49),.082,'butter',16)
            b.rod((sign*.93,y,.575),(sign*.806,y,.68),.015,'brass')
    for y in (-1.84,-.58,.68,1.92):
        b.box((0,y,1.527),(.815,.622,.044),'hull')
        b.box((0,y,1.554),(.735,.542,.023),'pane')
        b.box((0,y,1.57),(.021,.54,.011),'brass')
    for y,w in ((-3.46,.595),(3.22,.46)):
        b.rod((-w,y,.948),(w,y,.948),.026,'rim')
    b.rod((0,2.72,1.34),(0,2.83,1.34),.091,'brass',20)
    b.rod((0,2.83,1.34),(0,2.846,1.34),.068,'lamp',20)
    b.rod((-.39,-2.64,1.49),(-.39,-2.64,1.79),.082,'ink',20)
    b.rod((-.39,-2.64,1.72),(-.39,-2.64,1.76),.09,'brass',20)
    b.rod((.43,-3.305,.54),(.43,-3.305,1.663),.022,'brass')
    b.poly([(.43,-3.305,1.65),(.46,-3.82,1.477),(.43,-3.305,1.314)],[(0,1,2)],'lemon')
    for side in (-1,1):
        arc(b,(side*.39,2.77,.712),.115,.179,.082,'orange',count=32)
        for j in range(4):
            t=tau*j/4
            arc(b,(side*.39,2.77,.712),.111,.182,.088,'white',t-.19,t+.19,5)
    b.make(name+' | brightwork and glazing',boat,.003)
    solid(name+' vermilion rail',(0,-.08,.821),(1.544,5.286,.082),'cabin',boat,.009)
    solid(name+' transom',(0,-2.846,.724),(1.354,.065,.22),'cabin',boat,.024)
    return boat


def sign_y(y):
    return 1 if y>0 else -1
