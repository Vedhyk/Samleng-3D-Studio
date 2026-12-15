"""Batched meshes, parent groups and profiled solid sections."""
from math import sin, cos, tau, pi
import bpy
from mathutils import Vector, Euler
from .materials import M


def group(name,parent=None,loc=(0,0,0)):
    o=bpy.data.objects.new(name,None)
    bpy.context.scene.collection.objects.link(o)
    o.parent=parent
    o.location=loc
    return o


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


def arc(batch, center, inner, outer, depth, key, start=0, stop=tau, count=96):
    """A closed section follows an arc. Open segments get end caps."""
    x,y,z = center
    rows = []
    for i in range(count+1):
        a = start+(stop-start)*i/count
        rows.append([(x+r*sin(a),y+t*depth/2,z+r*cos(a))
                     for r,t in ((inner,1),(outer,1),(outer,-1),(inner,-1))])
    batch.rings(rows,key,abs(stop-start-tau)>.0001)


def line(batch, points, radius, key, n=10):
    for a,b in zip(points,points[1:]):
        batch.rod(a,b,radius,key,n)


def curve(p,q,r,s,n=22):
    return [tuple(a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+d*t**3
                  for a,b,c,d in zip(p,q,r,s)) for t in (i/n for i in range(n+1))]


def plate(batch, outline, y, depth, key):
    from mathutils.geometry import tessellate_polygon
    pts = [Vector((x,z,0)) for x,z in outline]
    if sum(a.x*b.y-a.y*b.x for a,b in zip(pts,pts[1:]+pts[:1])) < 0:
        pts.reverse()
    n = len(pts)
    tris = tessellate_polygon([pts])
    faces = list(tris)+[tuple(n+j for j in reversed(t)) for t in tris]
    faces += [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    batch.poly([(p.x,y+side*depth/2,p.y) for side in (-1,1) for p in pts],faces,key)
