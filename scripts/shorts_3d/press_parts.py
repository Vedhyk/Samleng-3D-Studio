"""Letterpress demonstrator. One unit represents 50 mm."""
import bpy
import math
from build_world import box, legend


def group(name, parent=None):
    o=bpy.data.objects.new(name,None)
    bpy.context.scene.collection.objects.link(o)
    o.parent=parent
    return o


def block(parent,name,size,loc,material,b=.015):
    o=box(name,size,loc,material,b)
    o.parent=parent
    o.modifiers.new('Crisp flats','WEIGHTED_NORMAL')
    return o


def round_part(parent,name,r,h,loc,m,vertical=False,n=80,b=.008):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=h,location=loc)
    o=bpy.context.object
    o.name=name
    o.parent=parent
    if not vertical:
        o.rotation_euler.x=math.pi/2
    o.data.materials.append(m)
    bevel=o.modifiers.new('Rolled edge','BEVEL')
    bevel.width=min(b,h*.36)
    bevel.segments=3
    for p in o.data.polygons:
        p.use_smooth=True
    o.modifiers.new('Lathe normals','WEIGHTED_NORMAL')
    return o


def screw(parent,x,y,z,m):
    round_part(parent,'Socket',.039,.019,(x,y,z),m['steel'],n=32)
    round_part(parent,'Hex recess',.019,.005,(x,y-.011,z),m['dark'],n=6)


def casing(root,m):
    block(root,'Casting',(1.72,.37,2.95),(0,.47,-.42),m['bone'],.13)
    block(root,'Gasket',(1.59,.056,2.78),(0,.28,-.42),m['dark'],.027)
    block(root,'Inlay',(1.55,.045,2.74),(0,.25,-.42),m['ink'])
    for x in (-.71,.71):
        for z in (.87,-1.70):
            screw(root,x,.215,z,m)
        block(root,'Pilaster',(.058,.12,1.84),(x,.194,-.36),m['brass'])
    for sign in (-1,1):
        z=sign*.798
        block(root,'Guide casting',(.61,.57,.223),(0,-.044,z),m['bone'],.045)
        block(root,'Bearing face',(.45,.035,.151),(0,-.336,z),m['ink'])
        for x in (-.16,.16):
            screw(root,x,-.362,z,m)
        for dz in (-.12,.12):
            round_part(root,'Bronze bush',.127,.036,(0,-.156,z+dz),m['brass'],True)
    block(root,'Heel',(1.52,.34,.30),(0,.47,-1.948),m['ink'],.04)
    block(root,'Foot',(1.85,1.28,.23),(0,.026,-2.18),m['ink'],.063)
    block(root,'Sole',(1.78,1.19,.053),(0,.026,-2.31),m['dark'])
    block(root,'Bed',(1.074,.73,.04),(0,-.155,-2.045),m['brass'])
    block(root,'Ink pad',(.96,.67,.05),(0,-.155,-2.025),m['red'])
    for x in (-.765,.765):
        round_part(root,'Stud',.063,.023,(x,-.35,-2.061),m['steel'],True,n=6)
    legend('Foundry','F O L I O   /   0 2',(0,-.619,-2.177),.085,m['bone']).parent=root


def drive(root,m,r):
    wheel=group('Flywheel',root)
    wheel.location.y=.066
    for radius,depth,y,key in [(.643,.158,.144,'brass'),(.61,.031,.059,'dark'),
                               (.574,.024,.036,'ink'),(.488,.015,.019,'dark'),
                               (.464,.013,.007,'ink'),(.136,.044,-.019,'steel'),
                               (.094,.025,-.05,'dark'),(.057,.026,-.069,'brass')]:
        round_part(wheel,'Stepped face',radius,depth,(0,y,0),m[key],n=128)
    for i in range(36):
        a=i*math.tau/36
        mark=block(wheel,'Graduation',(.018,.01,.059 if i%3==0 else .026),
                   (.529*math.sin(a),.022,.529*math.cos(a)),m['bone'],.003)
        mark.rotation_euler.y=a
    block(wheel,'Counterweight index',(.082,.026,.292),(0,-.009,.294),m['red'])
    block(wheel,'Throw',(.061,.025,r),(0,-.012,-r/2),m['gold'])
    round_part(wheel,'Sliding pin',.0999,.382,(0,-.182,-r),m['steel'])
    round_part(wheel,'Pin shoulder',.098,.034,(0,-.380,-r),m['dark'])
    round_part(wheel,'Pin head',.087,.029,(0,-.406,-r),m['gold'])
    round_part(wheel,'Cap',.033,.005,(0,-.422,-r),m['amber'],n=6)
    return wheel


def slider(root,m,prefix):
    carriage=group('Carriage',root)
    for sign in (-1,1):
        block(carriage,'Slot rail',(1.224,.205,.126),(0,-.156,.163*sign),m['blue'],.023)
        block(carriage,'Wear strip',(1.07,.014,.017),(0,-.261,.115*sign),m['ice'],.005)
        x=.569*sign
        block(carriage,'End bridge',(.096,.205,.282),(x,-.156,0),m['blue'])
        screw(carriage,x,-.265,0,m)
        length=1.19 if sign<0 else 1.16
        round_part(carriage,'Ram',.083,length,(0,-.156,sign*(.22+length/2)),m['steel'],True)
        round_part(carriage,'Ferrule',.115,.052,(0,-.156,sign*.25),m['brass'],True)
    round_part(carriage,'Top cap',.118,.057,(0,-.156,1.39),m['dark'],True)
    round_part(carriage,'Die holder',.182,.071,(0,-.156,-1.382),m['brass'],True)
    block(carriage,'Mount',(.609,.425,.079),(0,-.156,-1.447),m['dark'],.025)
    block(carriage,prefix+'Die',(.76,.49,.103),(0,-.156,-1.53),m['brass'],.021)
    block(carriage,prefix+'Index',(.335,.014,.048),(0,-.403,-1.53),m['dark'],.006)
    block(carriage,'Face',(.704,.451,.024),(0,-.156,-1.588),m['dark'],.006)
    return carriage


def assemble(m,prefix,r):
    root=group(prefix+'Press')
    casing(root,m)
    wheel=drive(root,m,r)
    ram=slider(root,m,prefix)
    gauge=group('Travel scale',root)
    block(gauge,'Standoff',(.146,.624,.28),(-.562,-.081,-1.51),m['ink'])
    block(gauge,'Rule',(.158,.045,.978),(-.562,-.405,-1.53),m['dark'])
    block(gauge,'Stroke',(.022,.012,2*r),(-.607,-.431,-1.53),m['gold'])
    for tick in range(-4,5):
        end=abs(tick)==round(10*r)
        block(gauge,'Division',(.132 if end else .054,.009,.018),
              (-.562 if end else -.524,-.438,-1.53+.1*tick),m['gold' if end else 'bone'],.003)
    pointer=block(ram,'Needle',(.167,.04,.033),(-.444,-.455,-1.53),m['red'],.005)
    block(pointer,'Tang',(.048,.111,.033),(.097,.05,0),m['red'],.004)
    return root,wheel,ram,r,gauge,pointer


def pose(rig,angle):
    root,wheel,ram,r,gauge,pointer=rig
    wheel.rotation_euler.y=angle
    ram.location.z=-r*math.cos(angle)
    x=-r*math.sin(angle)
    if abs(x)+.1>.521 or ram.location.z-1.60 < -2.000001:
        raise ValueError('Pin binds or die penetrates pad')
    if abs(ram.location.z)+.276>.678:
        raise ValueError('Ferrule strikes guide')
