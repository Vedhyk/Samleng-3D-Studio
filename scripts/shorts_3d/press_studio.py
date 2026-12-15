import bpy
from mathutils import Vector
from press_parts import block,round_part,group,screw


def finish(name,color,metal=0,rough=.33):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Metallic'].default_value=metal
    shader.inputs['Roughness'].default_value=rough
    return m


def studio(s):
    m=dict(bone=finish('Porcelain',(.87,.76,.55),.19),
           dark=finish('Graphite',(.009,.016,.025),.36),
           brass=finish('Satin brass',(.87,.444,.113),.72,.25),
           steel=finish('Chrome',(.57,.69,.8),.82,.2),
           blue=finish('Lagoon',(.005,.365,.76),.34,.23),
           ice=finish('Nickel',(.30,.89,1),.47),
           gold=finish('Lemon',(1,.68,.004),.08),
           amber=finish('Ochre',(.49,.15,.003),.35),
           red=finish('Vermilion',(.78,.038,.012)),
           ink=finish('Petrol',(.014,.068,.079),.37),
           wall=finish('Pine',(.018,.068,.064)),
           wood=finish('Cherry',(.26,.083,.028)))
    stage=group('Type room')
    block(stage,'Wall',(18,.4,16),(0,2,0),m['wall'])
    block(stage,'Worktop',(14,6,.32),(0,-.5,-2.4965),m['wood'],.06)
    for i in range(-12,13):
        block(stage,'Fluting',(.038,.081,10),(i*.34,1.78,0),m['ink'])
    for z in (-1.19,1.52):
        block(stage,'Type shelf',(12,.65,.085),(0,1.44,z),m['wood'])
        for i in range(-6,7):
            if abs(i)<3:
                continue
            x=.48*i
            round_part(stage,'Pigment',.19,.47,(x,1.42,z+.28),m['dark'],True)
            round_part(stage,'Paper band',.193,.226,(x,1.42,z+.28),m[['bone','red','blue'][i%3]],True)
            round_part(stage,'Lid',.203,.068,(x,1.42,z+.525),m['brass'],True)
    for pos,power,rgb,w,h in [((-3,-4,4),650,(1,.84,.69),3,4),
                              ((3,-2,.8),360,(.65,.86,1),1,4),
                              ((-.7,1,3),470,(1,.66,.34),3,1)]:
        lamp=bpy.data.lights.new('Softbox','AREA')
        lamp.shape='RECTANGLE'
        lamp.energy,lamp.size,lamp.size_y,lamp.color=power,w,h,rgb
        ob=bpy.data.objects.new('Bank',lamp)
        s.collection.objects.link(ob)
        ob.location=pos
        ob.rotation_euler=(Vector((0,0,-.4))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return m


def guard(root,m):
    shield=group('Removable bezel',root)
    for sign in [-1,1]:
        x=sign*.727
        block(shield,'Bracket',(.127,.69,1.23),(x,-.1,0),m['bone'],.044)
        block(shield,'Face',(.298,.087,1.26),(sign*.646,-.456,0),m['bone'],.041)
        for z in (-.49,.49):
            screw(shield,x,-.508,z,m)
    for sign in [-1,1]:
        block(shield,'Window', (1.45,.088,.174),(0,-.456,sign*.588),m['bone'],.04)
    return shield
