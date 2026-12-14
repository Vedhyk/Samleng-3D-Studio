"""Shared environment and motion primitives for the complete builds."""
import math
import random
import bpy
from mathutils import Vector
from pool_full_50s import box, cyl, setup_world_and_camera
from pool_materials import build_material_palette, make_pbr_mat, hex_rgba

def keys(obj, field, *points):
    for frame, value in points:
        setattr(obj, field, value)
        obj.keyframe_insert(field, frame=frame)

def show(obj, start, end=None):
    if start>1:
        keys(obj, 'hide_render', (1,True),(start,False))
    elif end:
        keys(obj,'hide_render',(1,False))
    if end:
        keys(obj,'hide_render',(end,True))
    return obj

def move(obj, start, finish, offset=(0,0,2)):
    pos=obj.location.copy()
    show(obj,start)
    keys(obj,'location',(start,pos+Vector(offset)),(finish,pos))
    return obj

def grow(obj,start,finish,axis=2):
    show(obj,start)
    s=obj.scale.copy()
    z=s.copy()
    z[axis]=.001
    bottom=obj.location.copy()
    bottom[axis]-=obj.dimensions[axis]/2
    keys(obj,'location',(start,bottom),(finish,obj.location.copy()))
    keys(obj,'scale',(start,z),(finish,s))
    return obj

def beam(a,b,w,mat,name='Beam'):
    a,b=Vector(a),Vector(b)
    obj=box(name,(w,w,(b-a).length),(a+b)/2,mat,.006)
    obj.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
    return obj

def mesh(name,verts,faces,mats,ids=None):
    m=bpy.data.meshes.new(name)
    m.from_pydata(verts,[],faces)
    for mat in mats: m.materials.append(mat)
    if ids: m.polygons.foreach_set('material_index',ids)
    o=bpy.data.objects.new(name,m)
    bpy.context.scene.collection.objects.link(o)
    return o

def foliage(M,theme):
    rng=random.Random(541+theme)
    rand=rng.uniform
    verts,faces,ids=[],[],[]
    def leaf(x,y,z,a,l,w,h,color):
        base=len(verts)
        for t,side,up in [(0,0,0),(.42,1,.15),(.55,0,.21),(.42,-1,.15),(1,0,0)]:
            verts.append((x+l*t*math.cos(a)-w*side*math.sin(a),
                          y+l*t*math.sin(a)+w*side*math.cos(a),z+t*h+l*up))
        for tri in [(0,1,2),(0,2,3),(1,4,2),(2,4,3)]:
            faces.append(tuple(base+i for i in tri));ids.append(color)
    for j in range(80):
        x,y=(rand(-7,7),rand(2.83,2.9)) if j<55 else (rng.choice((-1,1))*rand(2.65,3.6),rand(-.3,2.3))
        for i in range(32):
            leaf(x,y,.08,rand(0,6.28),rand(.1,.45),rand(.025,.08),rand(.15,.65),rng.randrange(4))
    for x,y,h in [(-2.65,1.7,2.55),(2.85,1.88,2.9),(-4.2,3.7,4),(4,4.5,4.3),(-1.9,5.2,3.4),(1.4,6,3.8)]:
        cyl('Bark',.072,h,(x,y,h/2),M['trunk'])
        for j in range(11):
            a=j*2.4
            top=Vector((x+math.sin(a)*rand(.3,.94),y+math.cos(a)*.75,h-rand(0,1.15)))
            beam((x,y,h-1.55),top,.047,M['trunk'])
            for i in range(125):
                v=Vector((rand(-1,1),rand(-1,1),rand(-.8,.8)))
                if v.length<1:
                    leaf(*(top+v*.58),rand(0,6.28),rand(.12,.38),.092,rand(-.17,.25),rng.randrange(4))
    mesh('Garden',verts,faces,[M[str(i)] for i in range(4)],ids)

def environment(M,theme):
    box('Lawn',(28,20,.15),(0,13,.01),M['grass'])
    for side in [-1,1]:
        box('Lawn',(10,10,.15),(side*8.2,0,.01),M['grass'])
    box('Privacy wall',(18,.17,1.37),(0,3.04,.69),M['coping'])
    for i in range(12):
        box('Slatted cedar',(15,.065,.083),(0,2.91,.33+.09*i),M['wood'],.005)
    for i in range(-5,6):
        box('Fence',( .11,.12,1.5),(i*1.38,2.87,.75),M['pump'])
    if theme!=2:
        for z in [0,2.45]:
            box('Villa',(8,3,2.48),(-.6,7.45,z+1.24),M['coping'])
            box('Terrace',(8.6,3.7,.2),(-.6,7.35,z+2.46),M['coping'])
            for i in range(7):
                box('Window',(.89,.08,1.98),(-3.68+i,5.91,z+1.16),M['window'],.015)
                box('Mullion',(.055,.18,2.2),(-4.16+i,5.84,z+1.2),M['wood'])
    foliage(M,theme)

def world(theme):
    scene,cam,target=setup_world_and_camera(20)
    scene.frame_end=1200
    scene.render.image_settings.compression=12
    scene.view_settings.exposure=.65
    cam.data.dof.aperture_fstop=6.3
    M=build_material_palette(1200)
    palette=['#255734','#47833A','#83AA44','#B2C954']
    if theme==1: palette=['#26483B','#3D745F','#6DA54B','#B0BB62']
    for k,c in enumerate(palette):
        M[str(k)]=make_pbr_mat('leaf'+str(k),None,c,emission=.14)
    for name,color,power in [('window','#284456',.25),('bronze','#B96B2F',0),('roof','#25384A',0),
                            ('warm','#FFB34D',0),('aqua','#1BF4FF',0),('liner','#10618C',0)]:
        M[name]=make_pbr_mat(name,None,color,emission=power,roughness=.36)
    for name,color in [('warm','#FFB34D'),('aqua','#1BF4FF')]:
        bs=M[name].node_tree.nodes.get('Principled BSDF')
        bs.inputs['Emission Color'].default_value=hex_rgba(color)
        keys(bs.inputs['Emission Strength'],'default_value',(1,0),(985,0),(1050,7))
    sun=next(o for o in scene.objects if o.type=='LIGHT')
    sun.data.animation_data_clear()
    sun.animation_data_clear()
    keys(sun,'rotation_euler',(1,(.67,-.45,-.55)),(960,(.67,-.45,-.55)),(1090,(1.22,-.44,-.7)))
    keys(sun.data,'color',(1,(1,.94,.82)),(960,(1,.94,.82)),(1100,(1,.53,.25)))
    bg=scene.world.node_tree.nodes.get('Background').inputs['Strength']
    scene.world.node_tree.animation_data_clear()
    keys(bg,'default_value',(1,1.04),(960,1.04),(1100,.62))
    for mat in ['water','mud_water']:
        nt=M[mat].node_tree
        next(node for node in nt.nodes if node.type=='BUMP').inputs['Distance'].default_value=.025
    environment(M,theme)
    return scene,cam,target,M

def shoot(cam,target,points):
    keys(cam,'location',*((f,p) for f,p,t in points))
    keys(target,'location',*((f,t) for f,p,t in points))

def light(name,xyz,color,energy):
    data=bpy.data.lights.new(name,'POINT')
    data.color=color
    data.shadow_soft_size=.21
    data.specular_factor=0
    keys(data,'energy',(1,0),(985,0),(1050,energy))
    obj=bpy.data.objects.new(name,data)
    obj.location=xyz
    bpy.context.scene.collection.objects.link(obj)


def turned(name, profile, material, start=0., arc=math.tau, steps=72):
    """Closed radial profile (radius, z), with solid section faces on partial turns."""
    verts, faces = [], []
    m = len(profile)
    closed = abs(arc-math.tau) < 1e-6
    for i in range(steps + int(not closed)):
        a = start + arc*i/steps
        verts.extend((r*math.cos(a),r*math.sin(a),z) for r,z in profile)
    for i in range(steps):
        a,b = i*m, ((i+1)*m)%len(verts)
        for j in range(m):
            k=(j+1)%m
            faces.append((a+j,b+j,b+k,a+k))
    if not closed:
        faces += [tuple(range(m)),tuple(reversed(range(steps*m,(steps+1)*m)))]
    obj=mesh(name,verts,faces,[material])
    for p in obj.data.polygons:
        p.use_smooth = p.index < steps*m and abs(p.normal.z)<.98
    return obj


def tube(name, points, radius, material):
    curve=bpy.data.curves.new(name,'CURVE')
    curve.dimensions='3D'
    curve.bevel_depth=radius
    curve.bevel_resolution=3
    curve.use_fill_caps=True
    spline=curve.splines.new('POLY')
    spline.points.add(len(points)-1)
    for p,co in zip(spline.points,points):
        p.co=(*co,1)
    obj=bpy.data.objects.new(name,curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def legend(name,text,xyz,size,mat):
    font=bpy.data.curves.new(name,'FONT')
    font.body=text
    font.align_x=font.align_y='CENTER'
    font.size=size
    font.extrude=.0008
    from pathlib import Path
    path=Path('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
    if path.exists():
        font.font=bpy.data.fonts.load(str(path),check_existing=True)
    obj=bpy.data.objects.new(name,font)
    bpy.context.scene.collection.objects.link(obj)
    obj.location=xyz
    obj.rotation_euler.x=math.pi/2
    obj.data.materials.append(mat)
    return obj
