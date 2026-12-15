"""Paired translating shoes under a continuous set of bearing rails."""
from math import sin,cos,radians,pi
from engine.mesh import Batch, group, solid

R=61.7/radians(20.97)
STEP=61.7/64

def arc(q):
    theta=q*STEP/R
    return R*sin(theta),R*(1-cos(theta)),theta

def place(obj,q,h):
    x,y,a=arc(q)
    obj.location=(x,y,h)
    obj.rotation_euler.z=a

def supports(root):
    rails=Batch()
    feet=[]
    for index,k in enumerate(('gold','jack')):
        pad=group('Walking gear '+k)
        b=Batch()
        for j in range(21):
            columns=range(-17,18,2) if j<6 else range(-5,6,2)
            if index==0:
                rails.box((0,1+2*j,1.57),(len(columns)*2,1.68,.26),'slate')
                for side in (-1,1):
                    rails.box((0,1+2*j+.76*side,1.465),(len(columns)*2,.13,.14),'chrome')
            for i,x in enumerate(columns):
                if (i+j)%2!=index:
                    continue
                y=1+2*j
                if j==0 and x in (-1,1):
                    solid(('Gold' if index==0 else 'Blue')+' shoe',(x,y,.135),(.96,1.5,.25),k,pad,.025)
                else:
                    b.box((x,y,.135),(.96,1.5,.25),k)
                b.box((x,y,.012),(.94,1.44,.024),'ink')
                b.box((x,y,.29),(.96,1.19,.081),'slate')
                b.rod((x,y,.31),(x,y,.95),.44,k,16)
                b.rod((x,y,.91),(x,y,1),.475,'slate',16)
                b.rod((x,y,.99),(x,y,1.24),.305,'chrome',16)
                if j<2:
                    for dx in (-.446,.446):
                        for dy in (-.46,.46):
                            b.rod((x+dx,y+dy,.33),(x+dx,y+dy,.405),.068,'chrome',6)
                    for z in (.4,.86):
                        b.rod((x,y,z),(x,y,z+.055),.45,'chrome',24)
                    b.box((x,y-.448,.66),(.47,.052,.25),'ink')
                    b.box((x,y-.485,.66),(.32,.029,.08),k)
                    for side in (-1,1):
                        b.rod((x+side*.38,y-.33,.34),(x+side*.38,y-.33,.94),.039,'steel')
                        b.rod((x+side*.29,y-.34,.66),(x+side*.49,y-.49,.66),.055,'ink')
                        b.rod((x+side*.49,y-.49,.66),(x+side*.49,y-.49,.39),.043,'red')
                # The head follows the pad horizontally but stays on the rails.
        b.make('Hydraulic bases '+k,pad)
        head=group('Slider '+k)
        b=Batch()
        for j in range(21):
            for i,x in enumerate(range(-17,18,2) if j<6 else range(-5,6,2)):
                if (i+j)%2!=index:
                    continue
                y=1+2*j
                b.rod((x,y,1.19),(x,y,1.35),.37,k)
                b.box((x,y,1.37),(.97,1.27,.14),k)
        b.make('Bearing plates '+k,head)
        feet.append((pad,head))
    rails.make('Load distribution',root)
    return feet

def gait(root,feet,q):
    """Half steps. When one set is grounded the other clears the paving."""
    n=int(q)
    t=q-n
    place(root,q,0)
    for i,(pad,head) in enumerate(feet):
        free=(n%2==i)
        u=max(0,min(1,(t-.13)/.74))
        station=n-.5+2*u if free else n+.5
        height=.205*min(1,t/.13,(1-t)/.13) if free else 0
        place(pad,station,height)
        place(head,station,0)
        assert abs(station-q)<.65 and (free or pad.location.z==0)
    assert min(p.location.z for p,h in feet)==0
