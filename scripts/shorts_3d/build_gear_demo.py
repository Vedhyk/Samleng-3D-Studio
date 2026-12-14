"""A short mechanical study for exercising a second, independent product profile."""
import math
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_world import box, cyl, mesh, turned, legend
from pool_materials import appliance_palette
from product_settings import configure_fast_eevee
from lookdev import product_camera
from scene_qa import require_visible

PI=math.pi
MODULE=.06


def plate(name, teeth, material):
    """Sampled involute flanks with radial root relief. Local axis is Y."""
    r=MODULE*teeth/2
    root,tip=r-1.25*MODULE,r+MODULE
    base=r*math.cos(math.radians(20))
    def inv(radius):
        t=math.acos(min(1,base/radius))
        return math.tan(t)-t
    def half(radius):
        return PI/(2*teeth)+inv(r)-inv(radius)-.002
    outline=[]
    for i in range(teeth):
        angle=i*2*PI/teeth
        low=max(base,root)
        heights=[root]+[low+(tip-low)*k/7 for k in range(8)]
        for side in [-1,1]:
            for radius in heights if side==-1 else heights[::-1]:
                a=angle+side*half(radius)
                outline.append((radius*math.cos(a),radius*math.sin(a)))
    n=len(outline)
    coords=[(x,y,z) for y in [-.05,.05] for x,z in outline]
    faces=[tuple(range(n)),tuple(reversed(range(n,n*2)))]
    faces += [(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)]
    obj=mesh(name,coords,faces,[material])
    bevel=obj.modifiers.new('Machined edges','BEVEL')
    bevel.width,bevel.segments=.004,3
    return obj


def wheel(teeth,z,m,color,name):
    obj=plate(name,teeth,m[color])
    obj.location.z=z
    r=MODULE*teeth/2
    for rad,depth,y,key in [(r-.092,.016,-.056,'iron'),(r-.114,.018,-.063,color),
                             (.133,.035,-.078,'rim'),(.105,.042,-.088,'black'),(.081,.043,-.096,'rim')]:
        cyl('Inset',rad,depth,(0,y,0),m[key],(90,0,0)).parent=obj
    for i in range(6):
        a=i*PI/3
        radius=(r+.025)*.5
        size=.034 if teeth==12 else .113
        x,h=radius*math.cos(a),radius*math.sin(a)
        cyl('Machined lip',size+.009,.009,(x,-.074,h),m['rim'],(90,0,0)).parent=obj
        cyl('Pocket',size,.011,(x,-.078,h),m['black'],(90,0,0)).parent=obj
    box('Keyway',(.09,.014,.016),(0,-.12,0),m['iron'],.005).parent=obj
    return obj


def setup(preview):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='BLENDER_EEVEE'
    s.render.fps=30
    configure_fast_eevee(s,preview)
    s.render.use_motion_blur=False
    s.world=bpy.data.worlds.new('Cool ambient')
    s.world.color=(.24,.30,.35)
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.camera=bpy.data.objects.new('Study',bpy.data.cameras.new('Study'))
    s.collection.objects.link(s.camera)
    m=appliance_palette()
    box('Stand',(5,.3,6),(0,.43,0),m['black'])
    box('Raised rim',(1.98,.16,3.36),(0,.24,0),m['rim'],.075)
    box('Housing',(1.94,.15,3.32),(0,.22,0),m['iron'],.07)
    for h,r in [(.78,.455),(-.3,.821)]:
        for i in range(48):
            a=i*PI/24
            x,z=r*math.sin(a),h+r*math.cos(a)
            if abs(z-.23)<.16:
                continue
            tick=box('Tick',(.008,.012,.04 if i%4==0 else .017),(x,.128,z),m['rim'],.002)
            tick.rotation_euler.y=a
    for x in (-.82,.82):
        for z in (-1.47,1.47):
            cyl('Fastener',.06,.034,(x,.132,z),m['rim'],(90,0,0))
            box('Slot',(.075,.012,.012),(x,.111,z),m['black'],.003).rotation_euler.y=x*z
    legend('Drive count','12 TEETH',(0,.113,1.43),.103,m['white'])
    legend('Driven count','24 TEETH',(0,.113,-1.32),.103,m['white'])
    wheels=[wheel(12,.78,m,'gold','Drive'),wheel(24,-.3,m,'ferrite','Driven')]
    for i,obj in enumerate(wheels):
        r=.36 if i==0 else .72
        # Opposite the tooth offset, so both white radial lines begin at twelve.
        offset=i*PI/24
        bar=box('Index',(.046,.023,r-.14),((r/2)*math.sin(offset),-.132,(r/2)*math.cos(offset)),m['white'],.01)
        bar.rotation_euler.y=offset
        bar.parent=obj
    for pos,power,rgb in [((-2,-3,3),350,(1,.85,.64)),((2,-2,0),190,(.66,.86,1))]:
        lamp=bpy.data.lights.new('Strip','AREA')
        lamp.energy,lamp.size,lamp.color=power,2.4,rgb
        ob=bpy.data.objects.new('Strip',lamp)
        s.collection.objects.link(ob)
        ob.location=pos
        ob.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return s,wheels


def evaluate(s,wheels,f,e):
    s.frame_set(f)
    t=max(0,min(1,(f-e['engage']+1)/(e['stop']-e['engage']+1)))
    wheels[0].rotation_euler.y=2*PI*t
    wheels[1].rotation_euler.y=-PI*t-PI/24
    move=min(1,f/e['mesh'])
    move=move*move*(3-2*move)
    product_camera(s,(.92*(1-move),-5,.23*(1-move)),(0,0,.02),2.39-.22*move)
    bpy.context.view_layer.update()


def main():
    source,folder,selection,*opts=sys.argv[sys.argv.index('--')+1:]
    plan=json.loads(Path(source).read_text())
    e=plan['events']
    s,wheels=setup('--preview' in opts)
    s.frame_end=plan['frames']
    for f in range(1,s.frame_end+1):
        evaluate(s,wheels,f,e)
        a,b=[obj.rotation_euler.y for obj in wheels]
        if abs(a+2*(b+PI/24))>1e-5 or (f>=e['stop'] and abs(a-2*PI)>1e-5):
            raise ValueError(f'Incorrect gear ratio at {f}')
        if f in [1,*e.values(),s.frame_end]:
            for obj in wheels:
                # Test upper/lower faces with mounted shaft caps as the visible heroes.
                require_visible(s,next(o for o in obj.children if o.name.startswith('Keyway')))
    for f in json.loads(Path(selection).read_text()):
        evaluate(s,wheels,f,e)
        s.render.filepath=str(Path(folder)/f'frame_{f:04d}.jpg')
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    main()
