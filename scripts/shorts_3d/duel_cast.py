"""Original jointed winter spectators, made from shaded volumes and swept curves."""
from math import sin, cos, tau, sqrt
import bpy
from mathutils import Vector
from engine.materials import material, M
from engine.mesh import group, solid
from engine.finish import grain, softbox
from engine.acting import acting

X,Y = 5.55,2.1
GLOVE = .086


def oval(name,parent,loc,size,key):
    mesh = bpy.data.meshes.get('Portrait sphere')
    if mesh is None:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,radius=1)
        obj = bpy.context.object
        mesh = obj.data
        mesh.name = 'Portrait sphere'
        for face in mesh.polygons:
            face.use_smooth = True
        mesh.materials.append(M[key])
    else:
        obj = bpy.data.objects.new(name,mesh)
        bpy.context.scene.collection.objects.link(obj)
    obj.material_slots[0].link = 'OBJECT'
    obj.material_slots[0].material = M[key]
    obj.name,obj.parent,obj.location,obj.scale = name,parent,loc,size
    return obj


def thread(parent,name,points,key,radius):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius
    data.bevel_resolution = 3
    line = data.splines.new('POLY')
    line.points.add(len(points)-1)
    for p,loc in zip(line.points,points):
        p.co = (*loc,1)
    data.materials.append(M[key])
    ob = bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    return ob


def portrait(root,i,team,skin,hair):
    head = group('Head',root,(0,0,1.61))
    oval('Face',head,(0,0,0),(.224,.209,.252),skin)
    eyes,brows = [],[]
    for side in (-1,1):
        oval('Ear',head,(side*.212,0,-.015),(.048,.036,.061),skin)
        oval('Rose',head,(side*.126,-.165,-.052),(.044,.011,.021),'blush').rotation_euler.z=side*.55
        eye = group('Blink',head,(side*.085,-.188,.005))
        eye.rotation_euler.z = side*.31
        oval('Sclera',eye,(0,0,0),(.049,.026,.061),'snow')
        pupil = group('Look',eye)
        oval('Iris',pupil,(0,-.021,0),(.034,.012,.046),hair)
        oval('Pupil',pupil,(0,-.031,0),(.023,.008,.033),'ink6')
        oval('Glint',pupil,(-.009,-.038,.018),(.009,.005,.011),'glint')
        eyes.append((eye,pupil))
        brow = oval('Brow',head,(side*.088,-.182,.085),(.052,.014,.012),hair)
        brow.rotation_euler.z=side*.34
        brows.append(brow)
        for j in range(3):
            oval('Curl',head,(side*(.202-j*.009),-.048+j*.046,.078-j*.044),
                 (.038,.061,.068 if not i else .092),hair)
    nose = oval('Nose',head,(0,-.21,-.033),(.029,.029,.027),skin)
    mouth = thread(head,'Smile',[(0,0,0)]*15,'lip',.008)
    gasp = oval('Gasp',head,(0,-.193,-.102),(.023,.009,.028),'lip')
    if i:
        for side in (-1,1):
            oval('Plait',head,(side*.209,.045,-.104),(.062,.084,.18),hair)
            oval('Hair tie',head,(side*.211,.044,-.22),(.055,.076,.024),'sun')
        for j in range(5):
            oval('Fringe',head,(-.126+j*.062,-.132,.125+.008*sin(j)),
                 (.052,.037,.034),hair).rotation_euler.y=.45
    else:
        for j in range(6):
            oval('Fringe',head,(-.124+j*.05,-.133,.125+.009*cos(j)),
                 (.047,.035,.034),hair).rotation_euler.y=-.36
    oval('Knit cap',head,(0,.018,.186),(.243,.224,.171),team)
    oval('Fold',head,(0,.005,.153),(.256,.239,.058),team)
    oval('Pom',head,(0,.034,.367),(.074,.074,.07),'snow' if i else team)
    for q in range(2):
        a = .143+.022*q
        thread(head,'Band',[(.252*sin(t*tau/60),.005-.238*cos(t*tau/60),a) for t in range(61)],
               'snow',.005)
    return head,eyes,brows,mouth,gasp,nose


def person(i):
    name,team,skin,hair = [('Kai','ocean','tan','ink6'),('Mia','marigold','peach','chestnut')][i]
    root = group(name,loc=(X+(.387 if i else -.387),Y,0))
    for side in (-1,1):
        oval('Trouser',root,(side*.102,0,.34),(.102,.124,.48),'indigo')
        oval('Boot',root,(side*.102,-.044,-.087),(.116,.185,.113),'ink6')
    body = group('Breath',root)
    for j in range(5):
        oval('Down jacket',body,(0,0,.747+j*.124),(.249-.007*abs(j-2),.177,.144),team)
    solid('Zip',(0,-.17,1.01),(.019,.022,.635),'indigo',body,.004)
    for j in range(3):
        oval('Snap',body,(0,-.187,.88+j*.139),(.013,.009,.013),'snow')
    oval('Neck',body,(0,0,1.369),(.117,.116,.134),skin)
    scarf = 'berry6' if i else 'sea6'
    for j in range(2):
        oval('Scarf',body,(0,0,1.307+j*.058),(.231,.212,.072),scarf)
    solid('Knit tail',(.124,-.176,1.173),(.092,.055,.335),scarf,body,.022).rotation_euler.y=-.16
    face = portrait(body,i,team,skin,hair)
    arms = []
    for side in (-1,1):
        inner = side==(1-2*i)
        upper = oval('Sleeve',body,(0,0,0),(.092,.092,.18),team)
        lower = oval('Forearm',body,(0,0,0),(.087,.087,.18),team)
        hand = oval(name+' mitten' if inner else 'Glove',body,(0,0,0),(GLOVE,.092,.098),team)
        thumb = oval('Thumb',body,(0,0,0),(.043,.041,.061),team)
        cuff = oval('Cuff',body,(0,0,0),(.082,.082,.045),'snow')
        arms.append((side,inner,upper,lower,hand,thumb,cuff))
    return body,face,arms


def limb(ob,a,b):
    ob.location = (a+b)/2
    ob.rotation_euler = (b-a).to_track_quat('Z','Y').to_euler()


def pose(actor,frame,e,i):
    body,(head,eyes,brows,mouth,gasp,nose),arms = actor
    a = acting(frame,e,i)
    body.location.z = a.rise
    head.rotation_euler = (a.nod,a.tilt,a.gaze)
    for (eye,pupil),brow in zip(eyes,brows):
        eye.scale.z = a.eyes
        pupil.location.x = .015*a.gaze
        brow.location.z = .085+a.brow
        brow.rotation_euler.y = -.17*(1 if brow.location.x>0 else -1)*a.smile
    for j,point in enumerate(mouth.data.splines[0].points):
        u = (j-7)/7
        x = .069*u*(1-.92*a.surprise)
        z = -.116+.034*a.smile*u*u
        point.co = (x,-.209*sqrt(1-(x/.224)**2-(z/.252)**2)-.004,z,1)
    gasp.scale = (.024*a.surprise,.011*a.surprise,.029*a.surprise)
    for side,inner,upper,lower,hand,thumb,cuff in arms:
        shoulder = Vector((side*.19,0,1.216))
        lift = a.lift if inner else 0
        wrist = Vector((side*((.142+.167*lift) if inner else .285),-.315+.007*lift,.965+.497*lift))
        if inner:
            wrist = wrist.lerp(Vector((side*(.387-GLOVE),-.372,1.215-a.rise)),a.bump)
        # Solve two equal-length segments with a pole below and outside the elbow.
        axis = (wrist-shoulder).normalized()
        pole = Vector((side*.39,.17,-1))
        offset = (pole-axis*pole.dot(axis)).normalized()
        elbow = (shoulder+wrist)/2+offset*sqrt(.268**2-(wrist-shoulder).length_squared/4)
        limb(upper,shoulder,elbow)
        limb(lower,elbow,wrist)
        hand.location = wrist
        thumb.location = wrist+Vector((-side*.038,-.065,.042))
        limb(cuff,elbow.lerp(wrist,.57),elbow.lerp(wrist,.75))


def cast(scene):
    for key,color in {'tan':(.57,.245,.105),'peach':(.88,.444,.227),'ink6':(.012,.009,.018),
            'chestnut':(.12,.028,.016),'snow':(.96,.93,.81),'lip':(.098,.012,.014),
            'blush':(.88,.206,.119),'indigo':(.014,.035,.083),'berry6':(.58,.023,.066),
            'sea6':(.006,.255,.25),'ocean':(.012,.19,.76),'marigold':(1,.42,.008)}.items():
        material(key,color,.58)
    for key in ('marigold','ocean','berry6','sea6'):
        grain(M[key],(.43,.76),(75,75,75))
    material('glint',(1,.98,.94),emit=1.8)
    softbox(scene,'Portrait key',(X-1.45,Y-2.4,3),(X,Y,1.4),(1,.72,.48),105,(2,2))
    softbox(scene,'Hair light',(X+1,Y+.68,2.75),(X,Y,1.55),(.39,.62,1),95,(1,1.5))
    solid('Viewing rail',(X,Y-.58,.802),(2.6,.128,.113),'chestnut',bevel=.021)
    for x in (-.84,.84):
        solid('Post',(X+x,Y-.58,.275),(.112,.119,1.05),'indigo',bevel=.01)
    return [person(i) for i in range(2)]
