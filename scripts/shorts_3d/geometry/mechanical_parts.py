"""Reusable mechanical geometry specs and Blender builders (V5)."""

DETAIL_TIERS = {
    'hero': {'bevel_width': 0.0025, 'bevel_segments': 3, 'include_fasteners': True},
    'secondary': {'bevel_width': 0.0015, 'bevel_segments': 2, 'include_fasteners': False},
    'background': {'bevel_width': 0.0, 'bevel_segments': 0, 'include_fasteners': False},
}


def detail_spec(role):
    """Return geometry detail budget based on viewer focus role."""
    key = str(role).strip().lower()
    if key not in DETAIL_TIERS:
        raise KeyError(f'Unknown detail role: {role}')
    return dict(DETAIL_TIERS[key])


def add_beveled_box(name, size, location=(0.0, 0.0, 0.0), role='hero', collection=None):
    """Create a beveled mechanical housing or block in Blender."""
    import bpy
    spec = detail_spec(role)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size[0], size[1], size[2])
    if spec['bevel_width'] > 0:
        mod = obj.modifiers.new(name='Bevel', type='BEVEL')
        mod.width = spec['bevel_width']
        mod.segments = spec['bevel_segments']
    if collection is not None:
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        collection.objects.link(obj)
    return obj


def add_fastener_bolt(name, radius=0.004, height=0.008, location=(0.0, 0.0, 0.0)):
    """Create a hex-head fastener bolt for mechanical mounting points."""
    import bpy
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=radius * 1.7, depth=height * 0.4, location=location)
    head = bpy.context.active_object
    head.name = name
    return head
