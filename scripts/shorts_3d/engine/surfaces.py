"""Local-space procedural finishes for Principled materials, in metre-scale scenes."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Surface:
    metal: float
    rough: tuple
    scale: tuple
    relief: float
    coat: float = 0
    variation: float = .12


FINISHES = {
    'satin brass': Surface(.86, (.19, .43), (5, 8, 145), .00045),
    'turned steel': Surface(.93, (.12, .29), (85, 7, 85), .00024),
    'cast iron': Surface(.68, (.36, .62), (54,)*3, .0018, variation=.26),
    'enamel': Surface(.23, (.2, .38), (38,)*3, .0006, .38),
    'powder coat': Surface(.32, (.29, .51), (62,)*3, .0011, .13),
    'limestone': Surface(0, (.46, .78), (9, 10, 23), .002, variation=.32),
    'walnut': Surface(0, (.28, .51), (42, 19, 2), .0009, .22, .58),
}


def surface(material, preset):
    """Apply once to a plain shader. Preserve authored base tint and emission sockets."""
    spec = FINISHES[preset]
    tree = material.node_tree
    shader = tree.nodes['Principled BSDF']
    inputs = shader.inputs
    if any(inputs[k].is_linked for k in ('Base Color', 'Normal', 'Roughness')):
        raise ValueError(f'{material.name} already has a surface network')
    inputs['Metallic'].default_value = spec.metal
    inputs['Coat Weight'].default_value = spec.coat
    shader.location = (540, 200)
    tree.nodes['Material Output'].location = (870, 200)

    def node(kind, x, y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = (x, y)
        return n

    link = tree.links.new
    coords = node('TexCoord', -740, 80)
    stretch = node('VectorMath', -540, 80)
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = spec.scale
    noise = node('TexNoise', -310, 80)
    noise.inputs['Scale'].default_value = 1
    noise.inputs['Detail'].default_value = 2
    link(coords.outputs['Object'], stretch.inputs[0])
    link(stretch.outputs[0], noise.inputs['Vector'])
    tint = node('ValToRGB', 5, 420)
    rgb = inputs['Base Color'].default_value[:3]
    for stop, sign in zip(tint.color_ramp.elements, (-1, 1)):
        stop.position = .5 + sign*.27
        stop.color = (*(min(1, c*(1+sign*spec.variation)) for c in rgb), 1)
    link(noise.outputs['Fac'], tint.inputs[0])
    link(tint.outputs[0], inputs['Base Color'])
    ramp = node('MapRange', 15, 100)
    ramp.inputs['To Min'].default_value, ramp.inputs['To Max'].default_value = spec.rough
    link(noise.outputs['Fac'], ramp.inputs[0])
    link(ramp.outputs[0], inputs['Roughness'])
    bump = node('Bump', 15, -220)
    bump.inputs['Strength'].default_value = .36
    bump.inputs['Distance'].default_value = spec.relief
    link(noise.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs[0], inputs['Normal'])
