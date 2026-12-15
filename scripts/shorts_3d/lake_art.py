"""Batched geometry and daylight for the Harderwijk model."""
from math import sin,cos,tau,pi
from pathlib import Path
import bpy
from mathutils import Vector,Euler
from product_settings import configure_fast_eevee

M={}


def group(name,parent=None,loc=(0,0,0)):
    o=bpy.data.objects.new(name,None)
    bpy.context.scene.collection.objects.link(o)
    o.parent=parent
    o.location=loc
    return o


def material(name,rgb,rough=.54,metal=0,emit=0,grain=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*rgb,1)
    tree=m.node_tree
    shader=tree.nodes.get('Principled BSDF')
    for key,val in [('Base Color',(*rgb,1)),('Roughness',rough),('Metallic',metal),
                    ('Emission Color',(*rgb,1)),('Emission Strength',emit)]:
        shader.inputs[key].default_value=val
    if grain:
        tex=tree.nodes.new('ShaderNodeTexCoord')
        noise=tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=grain
        noise.inputs['Detail'].default_value=3.5
        tree.links.new(tex.outputs['Object'],noise.inputs[0])
        ramp=tree.nodes.new('ShaderNodeValToRGB')
        for el,fac in zip(ramp.color_ramp.elements,[.38,1.55]):
            el.color=(*(c*fac for c in rgb),1)
        tree.links.new(noise.outputs['Fac'],ramp.inputs[0])
        tree.links.new(ramp.outputs[0],shader.inputs['Base Color'])
        if name=='lake':
            bump=tree.nodes.new('ShaderNodeBump')
            bump.inputs['Strength'].default_value=.34
            bump.inputs['Distance'].default_value=.105
            tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
            tree.links.new(bump.outputs[0],shader.inputs['Normal'])
    M[name]=m


def setup_light(preview):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='BLENDER_EEVEE'
    configure_fast_eevee(s,preview)
    s.render.use_motion_blur=False
    s.render.fps=30
    s.eevee.taa_render_samples=3 if preview else 7
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=.22
    s.camera=bpy.data.objects.new('Flight',bpy.data.cameras.new('Flight'))
    s.camera.data.clip_end=1200
    s.collection.objects.link(s.camera)
    s.world=bpy.data.worlds.new('Marine')
    s.world.use_nodes=True
    tree=s.world.node_tree
    sky=tree.nodes.new('ShaderNodeTexEnvironment')
    sky.image=bpy.data.images.load(str(Path(__file__).resolve().parents[2]/'tmp/pbr_assets/sky.exr'))
    bg=tree.nodes.get('Background')
    tree.links.new(sky.outputs[0],bg.inputs[0])
    bg.inputs[1].default_value=.55
    sun=bpy.data.lights.new('Noon','SUN')
    sun.energy=3.2
    sun.angle=.09
    key=bpy.data.objects.new('Noon',sun)
    s.collection.objects.link(key)
    key.rotation_euler=(.49,-.53,-.25)
    for k,c in dict(white=(.94,.94,.87),cream=(.93,.78,.49),red=(.86,.038,.009),
                    yellow=(1,.53,.007),green=(.015,.47,.21),orange=(1,.19,.01),
                    tile=(.52,.102,.032),grey=(.34,.405,.46),ink=(.014,.027,.052),
                    tyre=(.009,.011,.016),steel=(.33,.45,.54),wood=(.46,.206,.055),
                    soil=(.28,.115,.05),deep=(.003,.135,.23),mint=(.16,.76,.82),
                    leaf=(.12,.37,.038),pine=(.022,.156,.052),lime=(.34,.56,.058),
                    blue=(.012,.165,.55),sail=(1,.055,.008)).items():
        material(k,c,.27 if k in ('red','blue','yellow','steel') else .55,.45 if k=='steel' else 0)
    material('glass',(.018,.071,.11),.15,.35)
    material('concrete',(.63,.61,.55),grain=2.1)
    material('grass',(.25,.464,.054),grain=.55)
    material('lake',(.012,.34,.45),.21,.16,grain=1.75)
    material('road',(.058,.065,.075),grain=6)
    material('water',(.006,.36,.51),.28,0,.22)
    material('lamp',(1,.75,.36),emit=4)
    material('brake',(1,.012,.001),emit=1.4)
    return s


class Batch:
    def __init__(self):
        self.verts=[]
        self.faces=[]
        self.keys=[]

    def poly(self,v,faces,key):
        start=len(self.verts)
        self.verts.extend(v)
        for face in faces:
            self.faces.append(tuple(i+start for i in face))
            self.keys.append(key)

    def box(self,p,d,k,rot=None):
        pts=[(x*d[0]/2,y*d[1]/2,z*d[2]/2) for z in [-1,1]
             for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        if rot:
            mat=Euler(rot).to_matrix()
            pts=[mat@Vector(v) for v in pts]
        self.poly([(p[0]+x,p[1]+y,p[2]+z) for x,y,z in pts],
                  [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],k)

    def rings(self,rows,k,cap=True):
        n=len(rows[0])
        edges=[]
        for j in range(len(rows)-1):
            for i in range(n):
                a=j*n+i
                b=j*n+(i+1)%n
                edges.append((a,b,b+n,a+n))
        if cap:
            edges.extend([tuple(reversed(range(n))),tuple(range((len(rows)-1)*n,len(rows)*n))])
        self.poly(sum(rows,[]),edges,k)

    def rod(self,a,b,r,k,n=12,r2=None):
        axis=(Vector(b)-Vector(a)).normalized()
        u=axis.orthogonal().normalized()
        v=axis.cross(u)
        ring=[u*cos(tau*i/n)+v*sin(tau*i/n) for i in range(n)]
        self.rings([[Vector(a)+r*w for w in ring],[Vector(b)+(r if r2 is None else r2)*w for w in ring]],k)

    def make(self,name,parent=None,bevel=0,loc=(0,0,0)):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts,[],self.faces)
        keys=list(dict.fromkeys(self.keys))
        for k in keys:
            mesh.materials.append(M[k])
        mesh.polygons.foreach_set('material_index',[keys.index(k) for k in self.keys])
        mesh.update()
        o=bpy.data.objects.new(name,mesh)
        bpy.context.scene.collection.objects.link(o)
        o.parent=parent
        o.location=loc
        if bevel:
            mod=o.modifiers.new('Edge radii','BEVEL')
            mod.width=bevel
            mod.segments=3
            mod.use_clamp_overlap=False
            mod.harden_normals=True
            o.modifiers.new('Flat faces','WEIGHTED_NORMAL')
        return o


def solid(name,p,d,k,parent=None,bevel=0):
    b=Batch()
    b.box((0,0,0),d,k)
    return b.make(name,parent,bevel,p)
