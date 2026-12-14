"""Reusable vessel sections, switch assembly and dry/wet comparison rigs."""
import math
import random
import bpy
from build_world import box, cyl, legend, mesh, tube, turned


def group(before):
    return list(set(bpy.context.scene.objects)-before)


def objects():
    return set(bpy.context.scene.objects)


def visible(parts, state):
    for ob in parts:
        ob.hide_render=not state


def grains(m):
    rng=random.Random(32)
    v,f=[],[]
    for _ in range(980):
        x,y=rng.uniform(-.57,.57),rng.uniform(-.008,.53)
        if x*x+y*y>.57**2:
            continue
        z=rng.uniform(.683,.811) if y<.065 else rng.uniform(.779,.812)
        a=rng.random()*math.pi
        n=len(v)
        for j in range(5):
            h=math.pi*(j+.01)/4.02
            for k in range(8):
                u=.041*math.cos(h)
                t=.018*math.sin(h)*math.cos(k*math.pi/4)
                v.append((x+u*math.cos(a)-t*math.sin(a),y+t*math.cos(a)+u*math.sin(a),
                          z+.018*math.sin(h)*math.sin(k*math.pi/4)))
                if j:
                    b=n+8*j
                    c=(k+1)%8
                    f.append((b+k-8,b+c-8,b+c,b+k))
    obj=mesh('Short grain rice',v,f,[m['rice']])
    for p in obj.data.polygons:
        p.use_smooth=True


def band(name,lo,hi,r1,r2,mat,start=0):
    return turned(name,[(r1,lo),(r2,lo),(r2,hi),(r1,hi)],mat,start,math.pi)


def exterior(m):
    start=objects()
    turned('Lid',[(.001,1.35),(.8,1.35),(.8,1.4),(.68,1.46),(.4,1.49),(.001,1.49)],m['rim'])
    cyl('Gasket',.793,.034,(0,0,1.352),m['black'])
    for x in (-.18,.18):
        box('Post',(.082,.115,.13),(x,0,1.52),m['iron'])
    box('Lid grip',(.49,.135,.09),(0,0,1.61),m['black'],.041)
    cyl('Vent',.071,.045,(-.39,-.18,1.483),m['iron'])
    for x in (-.026,0,.026):
        box('Vent slit',(.012,.074,.005),(-.39+x,-.18,1.507),m['rim'],.002)
    band('Enamel front',.067,1.35,.72,.78,m['shell'],math.pi)
    for z in (.105,1.294):
        band('Bead',z,z+.02,.77,.784,m['rim'],math.pi)
    box('Control bezel',(.85,.115,.53),(0,-.775,.544),m['rim'],.056)
    box('Switch module',(.812,.085,.49),(0,-.82,.544),m['black'],.038)
    box('Travel slot',(.28,.035,.218),(0,-.86,.463),m['iron'],.017)
    lights=[]
    for x,label,col in [(-.196,'COOK','cook'),(.196,'WARM','warm')]:
        legend(label,label,(x,-.866,.715),.075,m['white'])
        box('Lens mount',(.17,.023,.045),(x,-.87,.636),m['iron'],.011)
        lights.append(box(label+' lens',(.145,.012,.024),(x,-.887,.636),m[col],.006))
    paddle=box('Paddle',(.39,.174,.083),(0,-.943,.42),m['rim'],.034)
    grip=box('Grip',(.34,.022,.048),(0,-1.03,.42),m['iron'],.01)
    return group(start),lights,paddle,grip


def cooker(m, offset=0, tag=''):
    before=objects()
    band('Back shell',.067,1.35,.724,.78,m['shell'])
    band('Insulation',.07,1.34,.705,.722,m['iron'])
    cyl('Foot',.73,.065,(0,0,.036),m['black'])
    for x in [-.84,.84]:
        box('Handle',(.24,.31,.10),(x,.06,1.19),m['black'],.042)
    band('Pot wall',.602,1.31,.602,.66,m['rim'])
    band('Pot floor',.591,.643,.001,.65,m['rim'])
    band('Rice',.644,.786,.001,.59,m['ivory'])
    grains(m)
    water=band('Water',0,1,.001,.593,m['water'])
    surface=band('Surface',0,.012,.001,.594,m['foam'])
    bubbles=[]
    for i in range(16):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=1)
        b=bpy.context.object
        b.name='Bubble'
        b.data.materials.append(m['foam'])
        bubbles.append(b)
    heaters=[]
    for side in [-1,1]:
        x=side*.425
        box('Heater plate',(.411,.42,.048),(x,.167,.559),m['copper'],.018)
        heaters.append(box('Hot strip',(.38,.018,.016),(x,-.043,.556),m['cook'],.007))
    box('Sensor bridge',(.355,.23,.048),(0,.039,.565),m['gold'],.012)
    disc=cyl('Ferrite',.157,.075,(0,0,.5035),m['ferrite'])
    legend('Disc legend','FERRITE',(0,-.16,.503),.042,m['white'])
    magnet=cyl('Magnet',.137,.085,(0,0,.4235),m['magnet'])
    label=legend('Magnet legend','MAGNET',(0,-.14,.4235),.038,m['white'])
    collar=cyl('Carrier',.15,.025,(0,0,.3685),m['rim'])
    rod=cyl('Plunger',.02,.088,(0,0,.312),m['gold'])
    spring=tube('Return coil',[(.072*math.cos(i*.146),.072*math.sin(i*.146),i/188)
                               for i in range(189)],.012,m["rim"])
    spring.location.z=.076
    beam=box('Rocker',(.53,.048,.034),(.246,-.07,.242),m['gold'],.012)
    cyl('Pivot',.036,.11,(.246,-.074,.242),m['iron'],(90,0,0))
    contact=box('Switch tip',(.119,.103,.048),(.492,-.07,.19),m['magnet'],.017)
    box('Power contact',(.109,.09,.036),(.492,-.07,.148),m['copper'],.006)
    box('Spring anchor',(.19,.16,.025),(0,0,.076),m['iron'],.008)
    box('Pivot support',(.055,.055,.185),(.246,.005,.151),m['iron'],.01)
    box('Terminal',(.085,.065,.071),(.492,-.07,.099),m['iron'],.01)
    if tag:
        legend('Case',tag,(0,-.2,1.55),.27,m['white'])
        box('Case badge',(.46,.08,.30),(0,-.115,1.55),m['teal'],.04)
    parts=group(before)
    for ob in parts:
        ob.location.x+=offset
    return {k:v for k,v in locals().items() if k in ("m","offset","parts","water","surface","bubbles","magnet","label","collar","rod","spring","beam","contact","heaters","disc")}


def pose(rig,u,level,frame,boiling):
    m=rig['m']
    for k,z in [('magnet',.4235),('label',.4235),('collar',.3685),('rod',.312)]:
        rig[k].location.z=z-.104*u
    rig['spring'].scale.z=.192-.104*u
    rig['beam'].rotation_euler.y=math.atan2(.052-.104*u,.246)
    rig['contact'].location.z=.19+.104*u
    for ob in rig['heaters']:
        ob.data.materials[0]=m['iron' if u>.5 else 'cook']
    rig['water'].location.z=.788
    rig['water'].scale.z=max(.001,level)
    rig['surface'].location.z=.788+level
    visible([rig['water'],rig['surface']],level>.01)
    for i,b in enumerate(rig['bubbles']):
        phase=(frame/37+i*.618)%1
        r=(.012+i%4*.0035)*math.sin(math.pi*phase)
        b.scale=(r,r,r)
        b.location=(rig['offset']-.51+i*.068+.012*math.sin(i+phase*6),-.012,.81+phase*(level-.02))
        b.hide_render=not boiling or level<.05
