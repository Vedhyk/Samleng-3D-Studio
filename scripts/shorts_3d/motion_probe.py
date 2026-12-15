"""Blender preflight. Run on cache hits too. Report actual land­mark motion and occlusion."""
import importlib
import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))


def project(scene, point):
    p=world_to_camera_view(scene,scene.camera,point)
    if p.z <= 0:
        raise ValueError('Landmark behind camera')
    return Vector((1080*p.x,1920*(1-p.y)))


def hits(scene,graph,obj,target):
    eye=scene.camera.matrix_world.translation.copy()
    direction=(target-eye).normalized()
    for _ in range(40):
        hit,point,_,_,other,_=scene.ray_cast(graph,eye,direction,distance=(target-eye).length+.002)
        if not hit:
            return False
        if other.original==obj:
            return True
        if not other.hide_render and other.type!='FONT':
            return False
        eye=point+direction*.0001
    return False


def sample(scene,obj):
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    ev=obj.evaluated_get(graph)
    if ev.hide_render or not obj.visible_get():
        raise ValueError(f'Invisible object {obj.name} at {scene.frame_current}')
    bounds=[Vector(c) for c in ev.bound_box]
    lo=Vector([min(v[i] for v in bounds) for i in range(3)])
    hi=Vector([max(v[i] for v in bounds) for i in range(3)])
    pivot=(lo+hi)*.5
    center=ev.matrix_world@pivot
    local=ev.matrix_world.inverted()@scene.camera.matrix_world.translation
    dominant=max(range(3),key=lambda i:abs(local[i]-pivot[i])/max(hi[i]-lo[i],1e-6))
    u,v=[i for i in range(3) if i!=dominant]
    points=[]
    for i in (-.33,0,.33):
        for j in (-.33,0,.33):
            q=pivot.copy()
            q[u]+=i*(hi[u]-lo[u])
            q[v]+=j*(hi[v]-lo[v])
            p=ev.matrix_world@q
            x,y=project(scene,p)
            if 0<x<1080 and 0<y<1920 and hits(scene,graph,obj,p):
                points.append([round(x,2),round(y,2)])
    if len(points)<5:
        raise ValueError(f'{obj.name} has only {len(points)}/9 visible samples at F{scene.frame_current}')
    return center,points


def probe(plan,preview):
    data=json.loads(plan.read_text())
    checks=json.loads(plan.with_suffix('.motion.json').read_text())
    module=importlib.import_module(Path(data['production']['builder']).stem)
    state=module.setup(preview,data['lip_sync']) if 'lip_sync' in data else module.setup(preview)
    args=state if isinstance(state,tuple) else (state,)
    scene=bpy.context.scene
    scene.frame_end=data['frames']
    records={}
    for name,config in checks.items():
        event=data['events'][name]
        a,b=[event+i for i in config['window']]
        obj=scene.objects[config['object']]
        module.evaluate(*args,a,data['events'])
        start,p0=sample(scene,obj)
        module.evaluate(*args,b,data['events'])
        end,p1=sample(scene,obj)
        # Reproject both positions with exactly the same camera. A dolly alone scores zero.
        vector=project(scene,end)-project(scene,start)
        axis=config['axis']
        travel=vector[0 if axis.endswith('x') else 1]*(-1 if axis.startswith('-') else 1)
        if travel<config['min_px']:
            raise ValueError(f'{name}: {obj.name} travel {travel:.2f}px on {axis}')
        records[name]=dict(frame=event,before=a,after=b,object=obj.name,axis=axis,
                           displacementPx=round(travel,3),startPoints=p0,endPoints=p1)
    return records


if __name__=='__main__':
    plan,destination,*flags=sys.argv[sys.argv.index('--')+1:]
    result=probe(Path(plan),'--preview' in flags)
    Path(destination).write_text(json.dumps(result,indent=2))
    print('V5 motion proof',[(k,v['displacementPx']) for k,v in result.items()])
