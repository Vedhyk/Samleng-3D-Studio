"""Pool, connected filtration circuit and full excavation sequence."""
import math
import random
import bpy
from mathutils import Vector
from build_world import box,cyl,keys,move,show,grow,mesh,light,shoot

def circuit(M):
    path=[(-1.22,-1.1,-.56),(-1.22,-1.34,-.56),(-1.22,-1.34,-1.48),
          (-.42,-1.34,-1.48),(.44,-1.34,-1.48),(1.22,-1.34,-1.48),
          (1.22,-1.34,-.55),(1.22,-1.1,-.55)]
    route=list(map(Vector,path))
    lengths=[(b-a).length for a,b in zip(route,route[1:])]
    for i,(a,b) in enumerate(zip(route,route[1:])):
        mat=M['pipe_orange' if i<4 else 'pipe_blue']
        pipe=cyl('Conduit',.061,lengths[i]+.015,(a+b)*.5,mat)
        pipe.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
        move(pipe,465+i*8,494+i*8,(0,-1.5,0))
        collar=cyl('Joint',.083,.135,a,mat,(90,0,0))
        move(collar,465+i*8,494+i*8,(0,-1.5,0))
    for x,r in [(-.35,.21),(.28,.27)]:
        move(cyl('Pump' if x<0 else 'Filter',r,.51,(x,-1.34,-1.48),M['pump'],(90,0,0)),525,573,(0,-2,0))
        for radius,y,mat in [(r*.88,-1.605,'coping'),(r*.72,-1.625,'roof'),(r*.41,-1.64,'aqua')]:
            move(cyl('Ring',radius,.035,(x,y,-1.48),M[mat],(90,0,0)),525,573,(0,-2,0))
    for n in range(4):
        start=820+n*42
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,radius=.075)
        orb=bpy.context.object
        orb.data.materials.append(M['flow_glow'])
        show(orb,start,start+121)
        for i in range(121):
            d=sum(lengths)*i/120
            for j,L in enumerate(lengths):
                if d<=L or j==len(lengths)-1:
                    pt=route[j].lerp(route[j+1],min(1,d/L))
                    pt.y-=.055+.28*max(0,min(1,(.72-abs(pt.x))/.22))
                    keys(orb,'location',(start+i,pt))
                    break
                d-=L

def build(M,cam,target):
    for z,h,m in [(-4.12,3.84,'soil'),(-2.05,.3,'clay'),(-1.84,.12,'soil')]:
        box('Stratum',(9,4.2,h),(0,.37,z),M[m])
    for x,y,w,d in [(0,2.1,6.4,1.8),(-2.45,0,1.5,2.4),(2.45,0,1.5,2.4)]:
        box('Bank',(w,d,1.84),(x,y,-.91),M['soil'])
        box('Grass',(w,d,.12),(x,y,.06),M['grass'])
    rng=random.Random(72)
    for i in range(40):
        x=rng.uniform(-3,3)
        cyl('Stone',rng.uniform(.02,.1),.07,(x,-1.73,rng.uniform(-2.17,-1.95)),M['bedrock'],(90,0,0))
    for i in range(5):
        x=(i-2)*.68
        for m,z,h in [('grass',.06,.12),('soil',-.89,1.78)]:
            plug=box('Excavation',(.68,2.4,h),(x,0,z),M[m],.005)
            show(plug,91,155+i*7)
            keys(plug,'location',(96+i*7,(x,0,z)),(154+i*7,(x-1,0,z+7)))
    mud=box('Mud',(3.38,2.39,1.22),(0,0,-1),M['mud_water'],.04)
    show(mud,1,91)
    keys(mud,'scale',(1,(1,1,.02)),(40,(1,1,1)),(90,(1,1,.01)))
    keys(mud,'location',(1,(0,0,-1.76)),(40,(0,0,-1.16)),(90,(0,0,-1.77)))
    grow(box('Gravel',(3.38,2.37,.26),(0,0,-1.64),M['gravel']),177,232)
    for i in range(7):
        vs,fs=[],[]
        for j in range(65):
            x,y,z=rng.uniform(-1.56,1.56),rng.uniform(-1.1,1.1),rng.uniform(-1.58,-1.5)
            k=len(vs)
            vs.extend([(x+.1,y,z),(x-.08,y-.05,z),(x,y+.09,z),(x,y,z+.07)])
            fs.extend([(k,k+1,k+2),(k,k+3,k+1),(k+1,k+3,k+2),(k+2,k+3,k)])
        move(mesh('Aggregate',vs,fs,[M['gravel']]),173+i*5,213+i*5,(.2,0,3))
    for i in range(9):
        move(cyl('Steel',.024,2.31,((i-4)*.39,0,-1.38),M['steel'],(90,0,0)),236+i*5,274+i*5)
    for i in range(6):
        move(cyl('Steel',.024,3.28,(0,(i-2.5)*.41,-1.33),M['steel'],(0,90,0)),274+i*5,311+i*5)
    grow(box('Slab',(3.4,2.4,.32),(0,0,-1.34),M['concrete']),332,378)
    for j,(x,y,w,d) in enumerate([(0,1.1,3.4,.2),(-1.6,-.1,.2,2.2),(1.6,-.1,.2,2.2)]):
        grow(box('Cast wall',(w,d,1.3),(x,y,-.53),M['concrete']),376+j*13,433+j*13)
    circuit(M)
    for i,(x,y,z,w,d,h) in enumerate([(0,-.08,-1.14,3,2.16,.065),(0,.96,-.52,3,.06,1.26),
                                       (-1.46,-.1,-.52,.06,2.14,1.26),(1.46,-.1,-.52,.06,2.14,1.26)]):
        for j,m in enumerate(['liner','tile']):
            pos=(x*(1-.022*j),y-.03*j*(i==1),z+.032*j*(i==0))
            grow(box(m,(w,d,h),pos,M[m],.004),573+i*6+42*j,606+i*6+42*j,0 if i<2 else 1)
    for i in range(12):
        grow(box('Deck plank',(5,.123,.09),(0,1.25+i*.13,.17),M['wood'],.004),654+i*3,683+i*3,0)
    for side in (-1,1):
        move(box('Coping',(.31,2.33,.1),(side*1.59,-.03,.15),M['coping']),662,695)
        move(box('Edge',(.045,2.1,.055),(side*1.401,-.1,-.12),M['aqua']),677,706)
        x=side*.89
        for z,y,l,m,rot in [(.28,1.92,1.27,'wood',0),(.37,1.69,.84,'cushion',0),(.54,2.31,.59,'cushion',34)]:
            move(box('Lounge',(.62,l,.095),(x,y,z),M[m],.037,(rot,0,0)),683,731,(side*3,0,0))
        light('Underwater',(side*.98,-.1,-.25),(.05,.78,1),46)
        light('Lantern',(side*1.95,2.24,.63),(1,.52,.18),38)
    move(box('Glass',(3.01,.055,1.33),(0,-1.165,-.5),M['glass']),710,766,(0,0,4.8))
    move(box('Edge',(3.01,.07,.025),(0,-1.165,.165),M['steel']),710,766,(0,0,4.8))
    water=box('Pool water',(2.8,2,1.01),(0,-.114,-.58),M['water'],.014)
    grow(water,766,893)
    for side in (-1,1):
        for n in range(3):
            x=side*(.87+.07*n)
            stream=cyl('Water jet',.029,1.21,(x,.80,-.51),M['water'])
            show(stream,766+n,893)
            keys(stream,'scale',(766+n,(.1,.1,1)),(780,(1,1,1)),(880,(1,1,.2)),(893,(.02,.02,.1)))
            keys(stream,'location',(766+n,(x,.80,-.51)),(880,(x,.80,-.026)),(893,(x,.80,.03)))
    shoot(cam,target,[(1,(2.5,-6.8,3.8),(0,0,-.57)),(90,(1.4,-5.9,3.45),(0,0,-.72)),
        (180,(-2.3,-6.9,4.4),(0,0,-.36)),(327,(-.6,-6.2,5),(0,0,-.92)),
        (460,(2.6,-6.7,3),(0,0,-.68)),(570,(.2,-6.6,1.4),(0,-1,-1)),
        (715,(-2.1,-6.8,3.5),(0,.1,-.25)),(823,(-1.3,-6.4,2),(0,-.7,-.59)),
        (932,(0,-6.8,1.2),(0,-1,-.92)),(1040,(2,-6.8,3.3),(0,0,-.32)),
        (1200,(3.3,-7.4,4.25),(0,.1,-.08))])
