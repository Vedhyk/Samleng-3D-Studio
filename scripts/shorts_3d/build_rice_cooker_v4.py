"""Blender background renderer. Explicit frame evaluation is independent of worker history."""
import json
import sys
import math
from pathlib import Path
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import biomes, char_presets, lookdev, pool_materials, scene_qa, v3_engine
from rice_components import cooker, exterior, pose, visible
from build_world import box, legend, tube


def ramp(f,a,b):
    t=min(1,max(0,(f-a)/(b-a)))
    return t*t*(3-2*t)


def setup(preview):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='BLENDER_EEVEE'
    s.camera=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
    s.collection.objects.link(s.camera)
    s.render.fps=30
    s.frame_end=1620
    v3_engine.configure_fast_eevee(s,preview)
    s.render.use_motion_blur=False
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.world=bpy.data.worlds.new('Daylight')
    s.world.color=(.27,.31,.37)
    m=pool_materials.appliance_palette()
    biomes.kitchen_set(m)
    main=cooker(m)
    front,lights,paddle,grip=exterior(m)
    hand=char_presets.pressing_finger(pool_materials.make_pbr_mat('Skin',None,'#B76E49'),
                                      pool_materials.make_pbr_mat('Nail',None,'#EFA589'))
    pair=[cooker(m,-1,'A'),cooker(m,1,'B')]
    arrows=[]
    for side in (-1,1):
        x=side*.217
        arrows.append(tube('Pull',[(x,0,0),(x,0,.1),(x-.023,0,.074),(x,0,.1),(x+.023,0,.074)],.006,m['warm']))
        arrows[-1].location=(0,-.15,.365)
    steam=[]
    for i in range(3):
        steam.append(tube('Vapor',[(.045*math.sin(j*.33+i),0,j*.011) for j in range(34)],.009,m['white']))
    return locals()


def evaluate(r,f,e):
    scene=r['s']
    scene.frame_set(f)
    main=r['main']
    split=1261<=f<1540
    whole=f<e['reveal'] or 1141<=f<1261 or f>=1540
    visible(main['parts'],not split)
    visible(r['front'],whole)
    for i,rig in enumerate(r['pair']):
        visible(rig['parts'],split)
        if split:
            pose(rig,ramp(f,e['prediction_release_B']-1,e['prediction_release_B']+3) if i else 0,
                 .31 if not i else 0,f,not i)
    u=ramp(f,e['teaser_release']-1,e['teaser_release']+3)-ramp(f,e['press_contact'],e['press_latched'])
    u+=ramp(f,e['main_release']-1,e['main_up'])
    if not split:
        pose(main,u,.31*(1-ramp(f,670,e['water_low'])),f,e['boil_visible']<=f<826)
    for i,light in enumerate(r['lights']):
        light.hide_render=not whole or 91<=f<136 or i!=int(f>=e["teaser_warm"] if f<91 else u>.5)
    for k in ('paddle','grip'):
        r[k].location.z=.412+.104*u
    hand=r['hand']
    lift=1-ramp(f,116,122)+ramp(f,136,143)
    hand.location=(-.12+1.56*(1-ramp(f,92,118)+ramp(f,138,158)),-.958,.445+.104*u+.095*lift)
    visible(hand.children_recursive,91<=f<=160)
    for arrow in r['arrows']:
        arrow.hide_render=not 911<=f<1071
        arrow.scale.z=1-.93*ramp(f,e['pull_weakens'],1070)
    for i,steam in enumerate(r['steam']):
        steam.hide_render=not 580<=f<806
        phase=(f/54+i*.33)%1
        steam.location=((i-1)*.204+.03*math.sin(phase*6),.09,1.12+.24*phase)
        steam.scale=(1,1,.8*math.sin(math.pi*phase))
    if f<=90:
        lookdev.product_camera(scene,(.12,-3.52,.97),(0,-.81,.585),1.29+.65*ramp(f,23,90))
    elif f<=210:
        lookdev.product_camera(scene,(-.55+.54*ramp(f,91,210),-4,1.44),(0,-.4,.67),2.1-.58*ramp(f,137,210))
    elif f<=465:
        t=ramp(f,211,350)
        lookdev.product_camera(scene,(-.36*(1-t),-3,.72-.39*t),(.09,0,.51-.19*t),1.65-.61*t)
    elif f<=825:
        t=ramp(f,466,600)-ramp(f,680,825)
        lookdev.product_camera(scene,(.14*t,-3,1.31+.95*t),(0,.12,.884+.17*t),1.66-.32*t)
    elif f<=1140:
        t=ramp(f,826,928)
        lookdev.product_camera(scene,(0,-3,.7-.32*t),(.1,0,.57-.21*t),1.49-.46*t)
    elif split:
        lookdev.product_camera(scene,(0,-6,1.34),(0,0,.78),4.02-.22*ramp(f,1261,1440))
    else:
        lookdev.product_camera(scene,(.13,-3.6,1.2),(0,-.58,.63),1.42+.58*ramp(f,1141,1260))
    bpy.context.view_layer.update()


def audit(r,e):
    for f in (1,15,16,122,129,136,210,211,330,450,826,951,1070,1074,1085,1141,1261,1476,1480,1540,1620):
        evaluate(r,f,e)
        if f in (15,16) and r['lights'][1].hide_render!=(f<e['teaser_warm']):
            raise ValueError('Early WARM light')
        if 122<=f<=136:
            finger=bpy.data.objects['Finger']
            point=min((finger.matrix_world@v.co for v in finger.data.vertices),key=lambda v:v.z)
            pad=r['paddle']
            delta=point-pad.location
            if abs(delta.x)>.158 or abs(delta.y)>.055 or not -.012<=delta.z-.0415<=.001:
                raise ValueError(f'Finger contact error at {f}: {delta}')
        if 1261<=f<1540:
            for i,rig in enumerate(r['pair']):
                scene_qa.check_latch(rig,i==1 and f>=1480)
                scene_qa.require_visible(r['s'],rig['magnet'])
        elif 211<=f<1141:
            scene_qa.check_latch(r['main'],f>=1074)
            scene_qa.require_visible(r['s'],r['main']['magnet'])
        elif f!=136:
            scene_qa.require_visible(r['s'],r['grip'])
    print('Scene QA passed: press, latch, release, comparison')


def main():
    plan,dest,selection,*args=sys.argv[sys.argv.index('--')+1:]
    data=json.loads(Path(plan).read_text())
    r=setup('--preview' in args)
    audit(r,data['events'])
    for f in json.loads(Path(selection).read_text()):
        evaluate(r,f,data['events'])
        r['s'].render.filepath=str(Path(dest)/f'frame_{f:04d}.jpg')
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    main()
