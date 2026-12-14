"""Raised cedar A-frame with visible joinery, fitted glazing and warm interior."""
import math
import random
import bpy

from build_world import box,cyl,move,beam,grow,light,shoot,mesh

def build(M,cam,target):
    rng=random.Random(139)
    nt=M['glass'].node_tree
    glass=nt.nodes.get('Principled BSDF')
    glass.inputs['Alpha'].default_value=.135
    glass.inputs['Transmission Weight'].default_value=0
    M['glass'].surface_render_method='BLENDED'
    box('Site',(11,11,.15),(0,-2.5,.005),M['grass'])
    for j in range(5):
        box('Path', (1.25,.57,.08),(0,-4.12-j*.67,.086),M['concrete'])
    verts,faces,ids=[],[],[]
    for i in range(60):
        x=rng.uniform(-16,16)
        y=rng.uniform(7,13)
        h=rng.uniform(2.9,6.7)
        for k in range(19):
            for j in range(15):
                a=j*math.tau/15+rng.uniform(-.3,.3)
                z=h*(.2+.04*k)
                length=rng.uniform(.69,1.25)*(1-k/21)
                tip=z-length*rng.uniform(.1,.5)
                q=len(verts)
                verts.extend([(x,y,z+.49),
                    (x+length*math.cos(a-.28),y+length*math.sin(a-.28),tip),
                    (x+length*math.cos(a),y+length*math.sin(a),tip+.13),
                    (x+length*math.cos(a+.28),y+length*math.sin(a+.28),tip)])
                faces.extend([(q,q+1,q+2),(q,q+2,q+3)])
                ids.extend([rng.randrange(3),rng.randrange(2)])
    mesh('Pine forest',verts,faces,[M[str(i)] for i in range(3)],ids)
    for side in [-1,1]:
        for j in range(4):
            x,y=side*1.21,-3.36-.92*j
            cyl('Path light',.049,.35,(x,y,.245),M['pump'])
            cyl('Cap',.056,.08,(x,y,.46),M['warm'])

    box('Earth',(9,7,3),(0,-.45,-1.57),M['soil'])
    for i in range(3):
        x=(i-1)*1.46
        for j in range(3):
            y=(j-1)*1.34
            start=2+i*14+j*9
            grow(box('Pad',(.65,.65,.12),(x,y,.14),M['gravel']),start,start+23)
            grow(box('Pier',(.36,.36,.42),(x,y,.4),M['concrete']),start+19,start+56)
            move(box('Bracket',(.39,.37,.06),(x,y,.64),M['steel']),start+50,start+82)
        move(box('Bearer',(.19,3.25,.21),(x,0,.775),M['wood']),129+i*11,168+i*11,(0,-4.9,0))
    for i in range(9):
        y=(i-4)*.38
        move(box('Joist',(3.65,.1,.16),(0,y,.96),M['wood']),174+6*i,213+6*i,(0,0,2.6))
    for i in range(19):
        y=(i-9)*.17
        grow(box('Floorboard',(3.69,.166,.07),(0,y,1.075),M['wood'],.004),254+i*3,285+i*3,0)
    for j in range(6):
        y=1.52-.608*j
        for side in (-1,1):
            rafter=beam((side*1.76,y,1.11),(0,y,4.3),.156,M['wood'],'Rafter')
            move(rafter,329+14*j,375+14*j,(side*2.9,0,1.3))
        move(box('Tie',(1.59,.14,.14),(0,y,2.945),M['wood']),362+14*j,401+14*j,(0,0,2.5))
    move(box('Ridge',(.18,3.85,.19),(0,0,4.37),M['wood']),456,497,(0,0,2.5))
    for i in range(13):
        h=3.17-abs(i-6)*.46
        grow(box('Back wall',(.25,.08,h),((i-6)*.254,1.55,1.11+h/2),M['wood']),495+3*i,536+3*i)
    for side in (-1,1):
        for i in range(12):
            y=1.76-i*.32
            angle=side*61.1
            for k,(w,m,t) in enumerate([(.318,'wood',.083),(.316,'roof',.046),(.017,'pump',.1)]):
                x=side*(1.01+.06*k)
                shingle=box('Standing seam',(4.08,w,t),(x,y,2.66+.036*k),M[m],.005,(0,angle,0))
                move(shingle,556+6*i+38*k,593+6*i+38*k,(side*2,0,1.15))
        move(beam((side*2.05,-1.95,.99),(side*.05,-1.95,4.54),.14,M['bronze']),698,739,(0,0,2))
    move(box('Cap',(.29,4,.14),(0,0,4.54),M['roof']),709,749,(0,0,2))
    for x in [-.94,.94]:
        for z,w,d,h,m in [(1.24,.83,1.7,.24,'wood'),(1.45,.87,1.65,.18,'cushion'),
                          (1.575,.87,1.05,.09,'liner'),(1.612,.64,.37,.14,'cushion')]:
            y=.39 if z<1.5 else (.06 if z<1.6 else .95)
            move(box('Bed',(w,d,h),(x,y,z),M[m],.05),740,791,(0,-4,0))
    move(box('Loft',(1.36,2.32,.095),(0,.33,3.06),M['wood']),751,805,(0,-4,0))
    for i in range(2):
        x=-.16+i*.46
        move(beam((x,-.71,1.12),(x,-.27,3.09),.05,M['wood']),776,813,(0,-4,0))
    for j in range(8):
        move(box('Step',(.48,.086,.047),(.07,-.69+.055*j,1.24+j*.245),M['wood']),776,813,(0,-4,0))
    for x in [-1.04,1.04]:
        move(cyl('Lamp',.13,.26,(x,.81,2.12),M['warm']),789,825,(0,0,.8))
        move(cyl('Cord',.011,.45,(x,.81,2.47),M['pump']),789,825,(0,0,.8))
        light('Sconce',(x,.79,2.01),(1,.47,.12),59)
    for i in range(-2,3):
        x=i*.54
        h=3.05-abs(x)*1.82
        move(box('Mullion',(.056,.09,h),(x,-1.55,1.11+h/2),M['roof']),813+i*4,865+i*4,(0,-3,0))
    for i in range(6):
        x1,x2=[-1.67,-1.08,-.54,0,.54,1.08,1.67][i:i+2]
        pane=mesh('Glass',[(x1,-1.55,1.11),(x2,-1.55,1.11),(x2,-1.55,4.2-abs(x2)*1.82),
                           (x1,-1.55,4.2-abs(x1)*1.82)],[(0,1,2,3)],[M['glass']])
        move(pane,832+i*6,878+i*6,(0,-2.3,0))
    move(box('Door lintel',(1.14,.09,.065),(0,-1.57,2.99),M['roof']),870,905,(0,-3,0))
    for side in [-1,1]:
        move(box('Door pull',(.03,.05,.35),(side*.09,-1.62,1.95),M['bronze']),883,915,(0,-2,0))
        for x in [.61,1.68]:
            grow(box('Deck post',(.135,.14,.96),(side*x,-2.49,.56),M['wood']),885,927)
        move(box('Beam',(.15,1.09,.15),(side*1.68,-2.1,.958),M['wood']),897,941)
        move(box('Stringer',(.125,1.45,.14),(side*.61,-3.12,.535),M['wood'],.009,(43,0,0)),918,966)
        light('Path',(side*.95,-2.71,1.2),(1,.52,.18),29)
    for i in range(7):
        move(box('Porch',(3.59,.141,.078),(0,-1.69-i*.145,1.071),M['wood']),917+4*i,949+4*i,(4,0,0))
    for i in range(5):
        move(box('Stair',(1.36,.235,.095),(0,-2.71-i*.23,.903-i*.174),M['wood']),933+5*i,971+5*i,(-3,0,0))
        grow(box('Step light',(1.14,.019,.028),(0,-2.83-i*.23,.89-i*.174),M['warm']),971+5*i,1000+5*i,0)
    light('Loft',(0,-.3,3.43),(1,.55,.25),35)
    for side in [-1,1]:
        beam_light=beam((side*1.64,-1.68,1.15),(side*.04,-1.68,4.16),.032,M['warm'])
        move(beam_light,865,904,(0,-1,0))
    for obj in bpy.context.scene.objects:
        if obj.type=='LIGHT' and obj.data.type=='POINT':
            obj.data.shadow_soft_size=.065
    shoot(cam,target,[(1,(2.6,-6.8,4.1),(0,-.1,.42)),(160,(1.3,-6.9,2.7),(0,0,.6)),
        (296,(-3.4,-7.3,4.1),(0,0,.84)),(435,(-2.6,-8.3,3.7),(0,0,2.22)),
        (560,(.6,-8.85,3.5),(0,0,2.34)),(701,(4.5,-8.8,4.6),(0,0,2.31)),
        (805,(.5,-8.6,2.66),(0,-.6,2.15)),(898,(-.5,-8.9,3.17),(0,-.56,2.12)),
        (965,(-2.3,-9.4,3.36),(0,-.93,1.93)),(1090,(-3.7,-10.1,3.33),(0,-.66,2.1)),
        (1200,(1.9,-10.2,3.25),(0,-.66,2.12))])
