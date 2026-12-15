"""Three silent opening studies. The production shot list stays untouched."""
from pathlib import Path
import sys, json
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from build_lift_power import setup, evaluate
from lift_power_hotel import HIGH, LOW, R, AXLE
from engine.camera import move, ease
from engine.motion import travel
from engine.materials import M
from engine.finish import softbox, night_exterior, grain


def finish(scene):
    night_exterior(scene, scene.objects['Apricot'], scene.objects['Sky'])
    softbox(scene, 'Copper edge', (-3,-2,9), (0,0,7), (1,.45,.16), 220, (.32,9))
    softbox(scene, 'Cool strip', (3,-2,8), (0,0,7), (.22,.71,1), 310, (.5,10))
    softbox(scene, 'Wheel reflection', (-1,-3,15), (0,0,14), (1,.87,.65), 155, (3,.23))
    for key in ['gold','brass','chrome','iron']:
        grain(M[key], (.14,.43))
    for key in ['jade','red','deep']:
        grain(M[key], (.19,.32), (38,38,38), .32)


def shot(scene, f, e, z):
    t = f-e['offset']
    u = travel(t, 1, 90, 17)
    if e['choice'] == 0:
        move(scene, ((-R,0,z+.15), .24,.13,3.55),
             ((0,0,6.5),-.08,.04,6.6), ease(t,1,53), 'tracking')
    elif e['choice'] == 3:
        move(scene, ((.22,-.32,AXLE),-.17,.17,3.76),
             ((1.62,-.4,12.32),.04,.06,6.95), u, 'cutaway')
    else:
        h = LOW+HIGH-z
        move(scene, ((.17,-.13,AXLE),.21,.09,3.87),
             ((R,0,h+.12),-.23,.035,3.75), u, 'tracking')


def check(scene, e, t, z):
    # Track the key object or the continuous rope during each handoff.
    if e['choice']==0:
        targets = [(-R,-.9,z)]
        if t >= 47:
            targets.append((R,-.45,LOW+HIGH-z))
    elif e['choice']==3:
        targets = [(0,-.4,AXLE)] if t < 42 else [(2.64,-1.4,AXLE)]
    else:
        h = LOW+HIGH-z
        u = travel(t,1,90,17)
        targets = [(R,0,AXLE+(h+.12-AXLE)*u)]
        if t <= 12:
            targets = [(0,-.4,AXLE)]
        elif t >= 71:
            targets = [(R,-.45,LOW+HIGH-z)]
    for point in targets:
        p = world_to_camera_view(scene, scene.camera, Vector(point))
        assert .025 < p.x < .975 and .035 < p.y < .965 and p.z > 0, (t,point,p)


def main():
    plan, folder, frames, *flags = sys.argv[sys.argv.index('--')+1:]
    d = json.loads(Path(plan).read_text())
    e = d['events']
    scene, rig = setup('--preview' in flags)
    if e.get("realism"):
        from volt_realism import dress
        dress(scene, rig)
    else:
        finish(scene)
    rig['camera'] = shot
    for t in json.loads(Path(frames).read_text()):
        evaluate(scene, rig, t+e['offset'], e)
        bpy.context.view_layer.update()
        check(scene,e,t,rig['car'].location.z)
        scene.render.filepath = str(Path(folder)/f'frame_{t:04d}.jpg')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
