"""One clock, seekable poses. Positive travel takes the loaded tank to camera right."""
from math import sin, cos, pi, radians
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from falkirk_art import H, R, OFFSET
from engine.camera import ease, progress, lens
from falkirk_lab import BENCH, SCALE, pose_lab
from falkirk_boat import DRAFT, STATIONS


def wheel_angle(f,e):
    if f<e['reveal']:
        return radians(38+47*progress(f,1,e['reveal']))
    if f<e['compare']:
        return radians(85+29*progress(f,e['reveal'],e['compare']))
    if f<e['model']:
        return radians(114+43*progress(f,e['compare'],e['model']))
    if f<e['replay']:
        return radians(25+50*progress(f,e['section'],e['replay']))
    return pi*ease(f,e['replay']+6,e['dock'])


def mechanics(rig,f,e):
    a = wheel_angle(f,e)
    rig['rotor'].rotation_euler.y = -a
    for sign,tank in zip((1,-1),rig['tanks']):
        tank.location = (sign*R*sin(a),0,R-sign*R*cos(a))
    diagram = e['section']<=f<e['replay']
    rig['diagram'].location.y = 0 if diagram else 500
    for i,g in enumerate(rig['gears']):
        g.rotation_euler.y = a if i%2==0 else -2*a+pi/30
    opening = ease(f,e['gate'],e['clear'])
    rig['gate'].location.z = -1.21*opening
    rig['seal'].location.z = 2*R-1.21*opening
    t = progress(f,e['depart'],e['end'])
    rig['boat'].location.y = 12.58*t*t*(1.7-.7*t)
    wake = rig['wake']
    wake.scale = (1,max(.001,t*1.51),1)
    wake.location.y = rig['boat'].location.y-3.4
    wake.hide_render = t<.14


def camera(scene,rig,f,e):
    x,_,z = rig['tanks'][0].location
    if f<e['reveal']:
        t = progress(f,1,e['reveal'])
        lens(scene,(x-.75-1.19*t,0,z+.29),1.035-.34*t,.311+.087*t,11.76+5.92*t,46)
    elif f<e['compare']:
        t = ease(f,e['reveal'],e['compare'])
        lens(scene,(.93-.93*t,1.17+1.92*t,H+.31),.58+.35*t,.32+.144*t,22.73+1.8*t,52)
    elif f<e['model']:
        t = progress(f,e['compare'],e['model'])
        lens(scene,(0,0,H+.52),-.56-.34*t,.83-.24*t,23.4-4.11*t,63)
    elif f<e['weigh']:
        t = ease(f,e['model'],e['lower']+42)
        u = ease(f,e['float']-75,e['weigh'])
        lens(scene,Vector(BENCH)+Vector((1.21+1.51*u,0,.74-.88*t-.61*u)),.021,.066,15.88-1.11*t-2.53*u,76)
    elif f<e['section']:
        t = ease(f,e['seat'],e['section'])
        lens(scene,Vector(SCALE)+Vector((0,0,-1.83)),0,.087,24.77-1.57*t,71)
    elif f<e['replay']:
        t = ease(f,e['section'],e['replay'])
        lens(scene,(0,-7.7,H+.2),.061-.061*t,.024,14.4+4.52*t,67)
    elif f<e['gate']-1:
        lens(scene,(0,-4.6,H+.54),.127,.049,22.36,66)
    elif f<e['depart']:
        lens(scene,(0,6.33,2*R+.42),pi,.166,4.21,35)
    else:
        t = ease(f,e['depart'],e['end'])
        lens(scene,(0,4.53+7.71*t,2*R+.29),1.65+.22*t,.91-.46*t,12.67+1.51*t,52)


def verify(scene,rig,f,e):
    loaded,other = rig['tanks']
    for sign,tank in zip((-1,1),rig['tanks']):
        axis = rig['rotor'].matrix_world @ Vector((0,0,sign*R))
        center = tank.matrix_world @ Vector((0,0,OFFSET))
        assert (axis-center).length<.0001, (f,'bearing alignment')
        assert (tank.matrix_world.to_3x3() @ Vector((0,0,1))).z>.99999
    assert abs(loaded.location.z+other.location.z-2*R)<.0001
    if e['section']<=f<e['replay']:
        gears = rig['gears']
        for i,g in enumerate(gears):
            if i%2==0:
                assert (g.matrix_world.to_3x3() @ Vector((0,0,1))).z>.99999
            if i:
                prev = gears[i-1]
                assert abs((prev.matrix_world.translation-g.matrix_world.translation).length-3.3)<.0001
                outer,idler = (prev,g) if i%2 else (g,prev)
                phase = 60*outer.rotation_euler.y+30*idler.rotation_euler.y
                assert abs(phase-pi)<.0001
    if f>=e['depart']:
        pos = rig['boat'].matrix_world.translation
        assert abs(pos.x)<.0001 and abs(pos.z-2*R)<.0001
        bed = bpy.data.objects['Aqueduct bed']
        water = bpy.data.objects['High water']
        top = water.location.z + water.dimensions.z/2
        assert abs(pos.z-top)<.0001 and abs(pos.x-water.location.x)<.0001
        assert pos.z-DRAFT>bed.location.z+bed.dimensions.z/2
        assert max(width for _,width in STATIONS)*1.07 < water.dimensions.x/2
        assert rig['gate'].location.z+.637 < -DRAFT
        assert rig['seal'].location.z+.294 < 2*R-DRAFT
    if e['compare']<=f<e['model']:
        points = [(x,y,.323) for x in (0,-1.2,1.2) for y in (0,-3,3)]
        any_visible(scene,bpy.data.objects['Return | canal water'],f,points)
    if e['model']<=f<e['weigh']:
        visible(scene,bpy.data.objects['Model vermilion rail'],f)
        if f>=e['spill']+17:
            any_visible(scene,rig['cup'],f,[(0,0,0),(-.58,0,0),(.52,0,0)])
    if e['weigh']<=f<e['section']:
        for name in ('Left brass shoe','Right brass shoe'):
            visible(scene,bpy.data.objects[name],f)
    if f<e['model'] or f>=e['section']:
        cabin_visible(scene,rig['boat'],f)


def cabin_visible(scene,boat,f):
    # Through an arch, at least one stretch of the roof must stay in view.
    points = [(x,y,1.46) for x,y in ((0,0),(.63,2.42),(-.63,2.42),(.63,-2.42),(-.63,-2.42))]
    any_visible(scene,boat,f,points)


def any_visible(scene,root,f,points):
    for i,xyz in enumerate(points):
        try:
            visible(scene,root,f,xyz)
            return
        except ValueError:
            if i==len(points)-1:
                raise


def visible(scene,root,f,xyz=(0,0,0)):
    point = root.matrix_world @ Vector(xyz)
    uv = world_to_camera_view(scene,scene.camera,point)
    if not (.04<uv.x<.96 and .085<uv.y<.765 and uv.z>0):
        raise ValueError(f'{root.name} outside safe picture at {f}: {uv}')
    eye = scene.camera.matrix_world.translation
    graph = bpy.context.evaluated_depsgraph_get()
    hit,_,_,_,object_hit,_ = scene.ray_cast(graph,eye,(point-eye).normalized())
    obj = object_hit.original if hit else None
    while obj:
        if obj==root:
            return
        obj = obj.parent
    raise ValueError(f'{root.name} occluded at {f} by {object_hit}')


def pose(scene,rig,f,e):
    mechanics(rig,f,e)
    pose_lab(rig,f,e)
    camera(scene,rig,f,e)
    bpy.context.view_layer.update()
    verify(scene,rig,f,e)
