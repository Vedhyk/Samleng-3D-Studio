"""Two-lane rolling demonstration. All positions are sampled from a shared physical clock."""
import sys
import json
from pathlib import Path
from math import hypot
sys.path.insert(0,str(Path(__file__).resolve().parent))

import bpy
from bpy_extras.object_utils import world_to_camera_view
from engine.materials import M, material
from engine.mesh import Batch, solid
from engine.surfaces import surface
from engine.camera import lens, ease
from engine.motion import blend
from race_clock import path, clock, TRACKS, RADIUS, BLUE, GOLD, MARGIN
from race_stage import setup_stage

LANES = (.58,-.58)


def ball(name, paint):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40,radius=RADIUS)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler.x = 1.570796327
    for k in (paint,'alabaster','rubber'):
        obj.data.materials.append(M[k])
    for face in obj.data.polygons:
        face.use_smooth = True
        p = face.center/RADIUS
        if abs(p.x-.36)<.088 or abs(p.x+.36)<.045:
            face.material_index = 1
        if abs(p.z)>.965:
            face.material_index = 2 if abs(p.z)<.988 else 1
    return obj


def ramp(i,y,trim):
    b = Batch()
    # Offset the track along the centre-path normal, including the slope at the finish.
    def point(u,d,side):
        x,z = path(u,i)
        k = .65*(1+i)*(1-u)**i
        a = d/hypot(1,k)
        return (x-k*a,y+side,z-a)

    for lo,hi,w,key in [(0,.12,.25,'carbon'),(.022,.053,.255,trim),
                         (.12,.155,.19,'alloy')]:
        rows = []
        for j in range(-5,108):
            rows.append([point(j/100,RADIUS+d,s) for d,s in
                         ((lo,-w),(hi,-w),(hi,w),(lo,w))])
        b.rings(rows,key)
    for j in range(21):
        x,_,z = point(j/20,RADIUS+.086,-.255)
        b.box((x,y-.258,z),(.013,.012,.041 if j%5==0 else .017),'alabaster')
        if j%5==0:
            x,_,z = point(j/20,RADIUS+.14,0)
            b.rod((x,y,-.2),(x,y,z),.057,'carbon',16)
            b.rod((x,y,-.155),(x,y,-.08),.145,'alloy',24)
            b.rod((x,y,z-.098),(x,y,z),.078,trim,16)
    # Status lights are separate from the centre-line sensor.
    b.rod((2.385,y,-.20),(2.385,y,.65),.038,'alloy',20)
    b.box((2.385,y,.65),(.254,.19,.223),'carbon')
    b.make('Lane '+str(i),bevel=.002)
    return solid('Timing lamp',(2.385,y-.103,.65),(.211,.042,.167),'rubber',bevel=.012)


def setup(preview):
    scene = setup_stage(preview)
    scene.render.use_motion_blur = False
    for key,rgb in [('cobalt',(.005,.21,1)),('sun', (1,.37,.004)),
                    ('carbon',(.023,.042,.084)),('alloy',(.4,.52,.61)),
                    ('alabaster',(.97,.99,1)),('rubber',(.003,.007,.02))]:
        material(key,rgb,.24,emit=.11 if key in ('sun','cobalt') else 0)
    for key in ('cobalt','sun'):
        surface(M[key],'enamel')
    surface(M['alloy'],'turned steel')
    material('blueLine',(.007,.45,1),emit=1.9)
    material('goldLine',(1,.34,.008),emit=1.9)
    material('lit',(.24,1,.42),emit=5)
    rig = []
    for i,(name,paint,trim) in enumerate([('Blue','cobalt','blueLine'),('Gold','sun','goldLine')]):
        rig.append((ball(name,paint),ramp(i,LANES[i],trim)))
    # Dashed finish reference on a plane parallel to the orthographic sensor.
    from math import sin, cos
    guide = Batch()
    for j in range(-13,14):
        v = j*.061
        if abs(abs(v)-.58*sin(.64))<.036:
            continue
        guide.box((2,v*sin(.64)-1.2*cos(.64),.65+v*cos(.64)+1.2*sin(.64)),
                  (.008,.006,.036),'lit',(-.64,0,0))
    guide.make('Finish reference')
    return scene,rig


def camera(s,f,e,rig):
    def u(a,b):
        return ease(f,e[a],e[b])
    a,h = 0,.51
    x,z,w = 0,1.96,5.88
    b,g = (ob.location for ob,_ in rig)
    def follow(width):
        return (b.x+g.x)*.5,(b.z+g.z)*.5,width
    if f<e['line']:
        x,z,w = follow(2.32+u('tease','line')*1.5)
    elif f<e['race']:
        a = -.22*(1-u('line','race'))
        w += .62*(1-u('line','race'))
    elif e['gold']<=f<e['dive']:
        # Move from fixed race coverage to the winner after crossing.
        x,z,w = blend((0,1.96,5.88),(1.60,.91,2.56),u('gold','dive'))
    elif e['dive']<=f<e['equal']:
        x,z,w = follow(2.25-.47*u('dive','equal'))
        a = .17-.33*u('dive','equal')
    elif e['equal']<=f<e['reset']:
        x,z,w = follow(3.46-1.41*u('equal','reset'))
    elif e['reset']<=f<e['again']:
        x,z,w = blend((-2,3.25,1.85),(0,1.96,5.88),u('reset','again'))
        a = .18*(1-u('reset','again'))
    elif e['again']<=f<e['photo']:
        x,z,w = follow(3.45)
    elif e['photo']<=f<e['close']:
        t = u('photo','blue')
        x,z,w = blend((1.51,1.02,2.69),(2,.65,1.55),t)
        w += 1.06*u('result','close')
        h = .64
    elif f>=e['close']:
        x,z,w = follow(2.18+3.25*u('close','end'))
        a = -.2*u('close','end')
    lens(s,(x,0,z),a,h,w,63)
    if e['photo']<=f<e['close']:
        s.camera.data.type = 'ORTHO'
        s.camera.data.ortho_scale = w*16/9
    else:
        s.camera.data.type = 'PERSP'


def evaluate(s,rig,f,e):
    s.frame_set(f)
    t,delay = clock(f,e)
    for i,(ob,light) in enumerate(rig):
        seconds = t-i*delay
        x,z,d,v = TRACKS[i].sample(seconds)
        ob.location = (x,LANES[i],z)
        ob.rotation_euler.y = d/RADIUS
        assert abs(.7*v*v-9.81*(3.25-z))<1e-6
        light.data.materials[0] = M['lit' if seconds>=TRACKS[i].finish-1e-9 else 'rubber']
    s.objects['Finish reference'].hide_render = not e['photo']<=f<e['close']
    camera(s,f,e,rig)


def check(s,rig,e,pose=evaluate):
    assert round(MARGIN*1000)==14 and GOLD<BLUE
    for f in range(1,e['end']+1):
        pose(s,rig,f,e)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        for ob,_ in rig:
            p = world_to_camera_view(s,s.camera,ob.location)
            assert .055<p.x<.945 and .16<p.y<.77 and p.z>0,(f,ob.name,p)
            eye = s.camera.matrix_world.translation
            ray = (ob.location-eye).normalized()
            if s.camera.data.type=='ORTHO':
                ray = -s.camera.matrix_world.col[2].xyz
                eye = ob.location-ray*5
            hit = s.ray_cast(graph,eye,ray)
            if hit[0] and hit[4].name=='Finish reference' and hit[4].hide_render:
                hit = s.ray_cast(graph,hit[1]+ray*.02,ray)
            assert hit[0] and hit[4].original==ob,(f,ob.name,hit[4])
    print('Visible both lanes',e['end'])


if __name__=='__main__':
    plan,out,selection,*flags = sys.argv[sys.argv.index('--')+1:]
    e = json.loads(Path(plan).read_text())['events']
    scene,rig = setup('--preview' in flags)
    scene.frame_end = e['end']
    if '--check' in flags:
        check(scene,rig,e)
    else:
        for f in json.loads(Path(selection).read_text()):
            evaluate(scene,rig,f,e)
            scene.render.filepath = str(Path(out)/f'frame_{f:04d}.jpg')
            bpy.ops.render.render(write_still=True)
