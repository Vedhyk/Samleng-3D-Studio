"""Named materials shared by geometry batches within a Blender scene."""
import bpy

M = {}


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
