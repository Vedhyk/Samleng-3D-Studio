"""Calibrated PBR material presets for metals, glass, plastics, liquids, and surface details."""

PBR_PRESETS = {
    'brushed_steel': {'base_color': (0.68, 0.70, 0.72, 1.0), 'metallic': 1.0, 'roughness': 0.28, 'ior': 1.5},
    'machined_brass': {'base_color': (0.85, 0.64, 0.24, 1.0), 'metallic': 1.0, 'roughness': 0.24, 'ior': 1.5},
    'anodized_dark': {'base_color': (0.12, 0.13, 0.15, 1.0), 'metallic': 0.85, 'roughness': 0.36, 'ior': 1.5},
    'borosilicate_glass': {'base_color': (0.94, 0.98, 1.0, 1.0), 'metallic': 0.0, 'roughness': 0.04, 'ior': 1.47, 'transmission': 0.95},
    'matte_abs': {'base_color': (0.18, 0.19, 0.21, 1.0), 'metallic': 0.0, 'roughness': 0.52, 'ior': 1.54},
    'clear_water': {'base_color': (0.82, 0.94, 0.99, 1.0), 'metallic': 0.0, 'roughness': 0.02, 'ior': 1.333, 'transmission': 0.98},
    'coffee_liquid': {'base_color': (0.14, 0.06, 0.02, 1.0), 'metallic': 0.0, 'roughness': 0.06, 'ior': 1.34, 'transmission': 0.35},
}


def get_material_preset(name):
    """Return a copy of the named V5 PBR preset."""
    key = str(name).strip().lower()
    if key not in PBR_PRESETS:
        raise KeyError(f'Unknown material preset: {name}')
    return dict(PBR_PRESETS[key])


def build_principled_material(name, preset_name):
    """Create a Blender Principled BSDF material from a V5 preset."""
    import bpy
    spec = get_material_preset(preset_name)
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    if bsdf is not None:
        bsdf.inputs['Base Color'].default_value = spec['base_color']
        bsdf.inputs['Metallic'].default_value = spec['metallic']
        bsdf.inputs['Roughness'].default_value = spec['roughness']
        bsdf.inputs['IOR'].default_value = spec['ior']
        if 'transmission' in spec and 'Transmission Weight' in bsdf.inputs:
            bsdf.inputs['Transmission Weight'].default_value = spec['transmission']
    return mat
