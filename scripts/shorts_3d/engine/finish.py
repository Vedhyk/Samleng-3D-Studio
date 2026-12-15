"""Opt-in Blender lighting and procedural surface finishes for preview and production."""
import bpy
from mathutils import Vector
from cinematography.lighting_profiles import get_lighting_profile


def softbox(scene, name, at, target, color, watts, dimensions):
    lamp = bpy.data.lights.new(name, 'AREA')
    lamp.shape = 'RECTANGLE'
    lamp.size, lamp.size_y = dimensions
    lamp.color, lamp.energy = color, watts
    lamp.use_shadow = False
    obj = bpy.data.objects.new(name, lamp)
    scene.collection.objects.link(obj)
    obj.location = at
    obj.rotation_euler = (Vector(target)-Vector(at)).to_track_quat('-Z','Y').to_euler()
    return obj


def night_exterior(scene, key, fill):
    p = get_lighting_profile('low_light_reveal')
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs['Strength'].default_value = p['world_strength']
    scene.view_settings.exposure += p['exposure']
    fill.data.energy = key.data.energy*p['fill_ratio']


def grain(material, roughness, scale=(12,12,100), coat=0):
    """Vary microsurface roughness in local coordinates without sliding on moving parts."""
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')
    coords = tree.nodes.new('ShaderNodeTexCoord')
    mapping = tree.nodes.new('ShaderNodeVectorMath')
    mapping.operation = 'MULTIPLY'
    mapping.inputs[1].default_value = scale
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 1
    noise.inputs['Detail'].default_value = 2
    ramp = tree.nodes.new('ShaderNodeMapRange')
    ramp.inputs['To Min'].default_value, ramp.inputs['To Max'].default_value = roughness
    tree.links.new(coords.outputs['Object'], mapping.inputs[0])
    tree.links.new(mapping.outputs[0], noise.inputs['Vector'])
    tree.links.new(noise.outputs['Fac'], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], shader.inputs['Roughness'])
    shader.inputs['Coat Weight'].default_value = coat
