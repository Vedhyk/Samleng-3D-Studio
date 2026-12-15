"""Summit race with separate two-shots on the viewing deck."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from bpy_extras.object_utils import world_to_camera_view
import build_summit as summit
from engine.acting import reaction, fade
from engine.camera import lens
from duel_cast import cast, pose, X,Y,GLOVE


def setup(preview):
    scene,lanes = summit.setup(preview)
    return scene,(lanes,cast(scene))


def evaluate(scene,rig,f,e):
    lanes,actors = rig
    summit.evaluate(scene,lanes,f,e)
    for i,actor in enumerate(actors):
        pose(actor,f,e,i)
    key = reaction(f,e)
    if key:
        scene.camera.data.type = 'PERSP'
        a,b = {'bet':('bet','race'),'shock':('shock','dive'),
               'reset':('reset','challenge'),'friends':('friends','end')}[key]
        u = fade(f,e[a],e[b])
        width = 1.69-.16*u if key!='friends' else 1.54+.23*u
        if key in ('shock','reset'):
            width = 1.41+.095*u
        lens(scene,(X,Y-.13,1.485),.095-.17*u,.043,width,41)


def check(scene,rig,e,pose_frame=evaluate):
    from motion_probe import hits
    lanes,actors = rig
    counts = {}
    for f in range(1,e['end']+1):
        pose_frame(scene,rig,f,e)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        key = reaction(f,e)
        counts[key or 'race'] = counts.get(key or 'race',0)+1
        objects = [a[1][-1] for a in actors] if key else [ob for ob,_ in lanes]
        if key:
            hands = [scene.objects[name+' mitten'] for name in ('Kai','Mia')]
            distance = (hands[0].matrix_world.translation-hands[1].matrix_world.translation).length
            assert distance >= 2*GLOVE-.0001,(f,distance)
            if f==e['bump']:
                assert abs(distance-2*GLOVE)<.0001
                objects += hands
        for ob in objects:
            target = ob.matrix_world.translation
            p = world_to_camera_view(scene,scene.camera,target)
            assert .055<p.x<.945 and .16<p.y<.77 and p.z>0,(f,ob.name,p)
            if scene.camera.data.type=='ORTHO':
                ray = -scene.camera.matrix_world.col[2].xyz
                hit = scene.ray_cast(graph,target-ray*5,ray)
                assert hit[0] and hit[4].original==ob,(f,ob.name,hit[4])
            else:
                assert hits(scene,graph,ob,target),(f,ob.name)
    print('Landmarks and contact verified',counts)


if __name__=='__main__':
    plan,out,selection,*flags = sys.argv[sys.argv.index('--')+1:]
    events = json.loads(Path(plan).read_text())['events']
    scene,rig = setup('--preview' in flags)
    scene.frame_end = events['end']
    if '--check' in flags:
        check(scene,rig,events)
    else:
        for f in json.loads(Path(selection).read_text()):
            evaluate(scene,rig,f,events)
            scene.render.filepath = str(Path(out)/f'frame_{f:04d}.jpg')
            bpy.ops.render.render(write_still=True)
