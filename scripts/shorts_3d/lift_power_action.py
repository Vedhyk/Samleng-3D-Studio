"""Frame-independent mechanics, camera blocking and physical checks."""
from math import pi, sin, cos, isclose
import bpy
from bpy_extras.object_utils import world_to_camera_view
from engine.materials import M
from engine.motion import travel
from engine.camera import ease, lens
from lift_power_hotel import AXLE, LOW, HIGH, RISER, R, FLOORS
from lift_power_machine import TIE, FLOOR

STROKE = HIGH-LOW
WRAP = pi*R
LENGTH = 2*(AXLE-TIE)-LOW-HIGH+WRAP
# Relative model masses only. No rated capacity is inferred from the luggage count.
EMPTY, COUNTER, CART = 10, 14, 7


def height(f,e):
    up = travel(f,e['start']-35,e['dock'],36)
    down = travel(f,e['release'],e['stop'],39)
    return LOW+STROKE*(up-down)


def mechanics(r,f,e):
    z = height(f,e)
    dz = z-height(f-1,e)
    weight = LOW+HIGH-z
    r['car'].location.z = z
    r['weight'].location.z = weight
    lengths = [AXLE-TIE-c for c in (z,weight)]
    for ob,length in zip(r['ropes'],lengths):
        ob.scale.z = length
    angle = (z-LOW)/R
    r['rotor'].rotation_euler.y = angle
    for i,mark in enumerate(r['marks']):
        u = (i+.5)*LENGTH/len(r['marks'])-lengths[0]
        if u<0:
            x,h,a = -R,AXLE+u,0
        elif u<WRAP:
            a = u/R
            x,h = -R*cos(a),AXLE+R*sin(a)
        else:
            x,h,a = R,AXLE+WRAP-u,pi
        mark.location = (x,-.225,h)
        mark.rotation_euler.y = a
    r['arrow'].rotation_euler.y = pi if f>=e['drop'] else 0
    r['arrow'].hide_render = not dz
    # The removable section of corridor exists only for the boarding shot.
    boarding = e['load']<=f<e['drop']
    r['landing'].hide_render = not boarding
    r['cart'].scale = (1,)*3 if f>=e['load'] else (0,)*3
    # Roll across the two measured contacts at constant speed between the axles.
    v = .92/(e['threshold']-e['frontWheel'])
    y = -1.398+(max(e['roll'],min(f,e['park']))-e['frontWheel'])*v
    if f>e['threshold']:
        t = min(1,(f-e['threshold'])/(e['park']-e['threshold']))
        y = -.478+v*(e['park']-e['threshold'])*t*(1-t*.5)
    r['cart'].location.y = y
    for wheel in r['wheels']:
        wheel.rotation_euler.x = -y/.105
    assert min(lengths)>0 and isclose(sum(lengths)+WRAP,LENGTH)
    assert isclose(r['rotor'].rotation_euler.y*R,z-LOW,abs_tol=1e-6)
    assert abs(r['car'].location.z+r['weight'].location.z-LOW-HIGH)<1e-5
    if f in (e['frontWheel'],e['threshold']):
        axle = .46 if f==e['frontWheel'] else -.46
        assert isclose(y+axle,-.938)
    assert not boarding or (z==HIGH and not dz)
    if f>=e['park']:
        assert -.92<y-.585 and y+.585<.61
    mass = EMPTY+(CART if f>=e['park'] else 0)
    assert (mass-COUNTER)*dz<=0
    return dz,z


def flow(r,f,e,dz):
    live = bool(dz) and (e['sheave']<=f<e['load'] or f>=e['reverse'])
    r['wire'].hide_render = not live
    # Outbound packets run left to right for both signs of angular velocity.
    step = .101
    for i,ob in enumerate(r['sparks']):
        d = ((f-e['relay'])*step+RISER-1.2-0.025+2.6*i)%(2.6*len(r['sparks']))
        vertical = d>RISER-1.2
        x = min(RISER,1.2+d)
        z = AXLE-max(0,d-(RISER-1.2))
        ob.location = (x,-1.581 if not vertical else -1.397,z)
        ob.rotation_euler.y = pi/2 if vertical else 0
        arrow = r['tips'][i]
        arrow.location = ob.location
        arrow.rotation_euler = ob.rotation_euler
        ob.hide_render = not live or z<LOW or (f>e['release'] and d>(f-e['release'])*step)
        arrow.hide_render = ob.hide_render
    for i,h in enumerate(FLOORS):
        early = e['firstBank']+round((HIGH-h)/step)
        late = e['secondBank']+round((HIGH-h)/step)
        level = (ease(f,early+4,early+10)*(1-ease(f,e['dock'],e['load']))
                 +ease(f,late+4,late+10))
        branch = r['branches'][i]
        delay = f-(early if f<e['drop'] else late)
        branch.hide_render = not live or not 0<=delay<7
        branch.location.x = RISER+delay*.075
        shader = M['suite'+str(i)].node_tree.nodes.get('Principled BSDF')
        color = (.006+.994*level,.018+.34*level,.038+.04*level,1)
        shader.inputs['Base Color'].default_value = color
        shader.inputs['Emission Strength'].default_value = level*4


def camera(s,f,e,z):
    if f<e['section']:
        t = ease(f,15,e['section'])
        lens(s,(-R+1.27*t,0,z+.39+1.26*t),.20-.155*t,.104-.09*t,3.59+2.79*t)
    elif f<e['sheave']:
        t = ease(f,e['section'],e['sheave'])
        lens(s,(0,0,6.61),.048-.112*t,.046,6.45-.87*t)
    elif f<e['feed'] or e['reverse']<=f<e['hotel']:
        start = e['sheave'] if f<e['feed'] else e['reverse']
        t = ease(f,start,start+119)
        lens(s,(.854,-.34,13.94),-.145+.273*t,.175-.12*t,5.68-.28*t,60)
    elif f<e['load']:
        t = ease(f,e['feed'],e['load'])
        lens(s,(.52,-.25,11.63-.43*t),-.085+.16*t,.086,8.62+.75*t)
    elif f<e['drop']:
        t = ease(f,e['load'],e['drop'])
        lens(s,(-R,-1.65+1.47*t,HIGH+.04),.54-.401*t,.397-.285*t,4.05-.58*t)
    elif f<e['reverse']:
        t = ease(f,e['drop'],e['reverse'])
        lens(s,(0,0,7.82-1.13*t),-.065+.125*t,.052,9.12-2.76*t)
    else:
        t = ease(f,e['hotel'],e['end'])
        lens(s,(.14,0,10.17-.34*t),.065-.22*t,.062+.063*t,10.99+1.57*t,68)


def pose(s,r,f,e):
    dz,z = mechanics(r,f,e)
    flow(r,f,e,dz)
    r.get("camera", camera)(s,f,e,z)


def sightlines(s,r,e):
    """Run from Blender as a separate draft check, including every cut boundary."""
    for f in range(1,e['end']+1):
        pose(s,r,f,e)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        eye = s.camera.matrix_world.translation
        names = []
        if f<e['sheave'] or e['feed']<=f<e['load'] or e['drop']<=f<e['reverse'] or f>=e['hotel']:
            names.append('Cab sill')
        if e['section']<=f<e['sheave'] or e['drop']<=f<e['reverse'] or f>=e['hotel']:
            names.append('Coral ingot')
        if e['load']<=f<e['drop']:
            names.append('Trunk band')
        if e['sheave']<=f<e['load'] or f>=e['reverse']:
            names.append('Indexed traction sheave')
        if e['sheave']<=f<e['feed'] or e['reverse']<=f<e['hotel']:
            names.append('DRIVE')
            for pulse in r['sparks']:
                if not pulse.hide_render and pulse.location.z>=AXLE-.3:
                    p = world_to_camera_view(s,s.camera,pulse.location)
                    assert .04<p.x<.9 and .18<p.y<.77,(f,pulse.name,p)
        for name in names:
            obj = s.objects[name]
            target = obj.matrix_world.translation
            p = world_to_camera_view(s,s.camera,target)
            assert .04<p.x<.95 and .045<p.y<.78 and p.z>0,(f,name,p)
            ray = (target-eye).normalized()
            # The center of the typeset word can fall between glyphs.
            # Accept its recessed backing panel only on the same ray.
            if name=='DRIVE':
                target = target+ray*.13
            at = eye.copy()
            for _ in range(20):
                hit,point,_,_,other,_ = s.ray_cast(graph,at,ray,distance=(target-at).length+.01)
                assert hit,(f,name,'miss')
                if name=='DRIVE' and other.name=='Power return • diagram':
                    break
                if other.original==obj:
                    break
                assert other.hide_render,(f,name,other.name)
                at = point+.0001*ray
            else:
                raise ValueError((f,name,'blocked'))
    print('Verified critical landmarks on all frames through',e['end'])
