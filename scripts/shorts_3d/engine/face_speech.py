"""Speech surface fitted to the ellipsoidal faces of the summit cast."""
from math import sqrt, sin
import bpy
from engine.materials import M

N = 16


def attach(scene, actor, name, track):
    head = actor[1][0]
    mesh = bpy.data.meshes.new(name+' articulation')
    quads = [(i,i+4,i+5,i+1) for i in range(4*N) if i%4 != 3]
    mesh.from_pydata([(0,0,0)]*(4*(N+1)), [], quads)
    for key in ('berry6','lip','snow'):
        mesh.materials.append(M[key])
    for j,face in enumerate(mesh.polygons):
        face.material_index = j%3
        face.use_smooth = True
    obj = bpy.data.objects.new(name+' speech',mesh)
    scene.collection.objects.link(obj)
    obj.parent = head
    obj['track'] = [float(v) for pair in track for v in pair]
    return obj


def articulate(actor, obj, f, index):
    head,_,brows,smile,gasp,_ = actor[1]
    track = obj['track']
    opening,shape = track[2*f-2],track[2*f-1]
    talking = opening>0
    smile.hide_render = gasp.hide_render = talking
    obj.hide_render = not talking
    if not talking:
        return
    # Pose is reset by duel_cast before every sample, including random seeks.
    if index:
        brows[1].location.z += .013*opening
        head.rotation_euler.y += .045*sin(f*.26)
    else:
        head.rotation_euler.x += .047*sin(f*.32)
    half = .064-.019*shape
    teeth = opening*.22 if shape<=0 else .04*opening
    for col in range(N+1):
        u = 2*col/N-1
        x = half*u
        height = (.012+.067*opening)*sqrt(1-u*u)
        top = -.105+.016*opening+(.018-.012*shape)*u*u
        for row,v in enumerate((0,.21*opening,1-teeth,1)):
            z = top-height*(1-v)
            y = -.209*sqrt(1-(x/.224)**2-(z/.252)**2)-.007
            obj.data.vertices[col*4+row].co = (x,y,z)
    obj.data.update()
