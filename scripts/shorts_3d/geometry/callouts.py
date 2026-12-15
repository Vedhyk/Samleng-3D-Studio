"""Reusable 3D callout primitives: force/airflow arrows and dimension rulers."""
import math


def arrow_spec(start, end, radius=0.035, head_ratio=0.26, color='#FF3B30'):
    """Compute vector geometry spec for a 3D arrow from `start` to `end`."""
    sx, sy, sz = (float(v) for v in start)
    ex, ey, ez = (float(v) for v in end)
    dx, dy, dz = ex - sx, ey - sy, ez - sz
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length < 1e-4:
        raise ValueError('Arrow start and end points must differ')
    head_len = round(length * float(head_ratio), 4)
    shaft_len = round(max(1e-4, length - head_len), 4)
    return {
        'start': (sx, sy, sz),
        'end': (ex, ey, ez),
        'length': round(length, 4),
        'shaft_len': shaft_len,
        'head_len': head_len,
        'radius': float(radius),
        'head_radius': round(float(radius) * 2.2, 4),
        'color': color,
    }


def ruler_spec(height_m, step_m=5.0, width=0.18):
    """Return tick positions and labels for a vertical 3D scale ruler."""
    h = float(height_m)
    step = float(step_m)
    if h <= 0 or step <= 0:
        raise ValueError('height_m and step_m must be positive')
    ticks = []
    z = 0.0
    while z <= h + 1e-6:
        ticks.append(round(z, 3))
        z += step
    return {'height_m': h, 'step_m': step, 'width': float(width), 'ticks': ticks}


def _emissive_mat(name, hex_color, strength=2.2):
    import bpy
    from pool_materials import hex_rgba
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    rgba = hex_rgba(hex_color)
    if bsdf:
        bsdf.inputs['Base Color'].default_value = rgba
        bsdf.inputs['Roughness'].default_value = 0.28
        bsdf.inputs['Emission Color'].default_value = rgba
        bsdf.inputs['Emission Strength'].default_value = strength
    return mat


def add_3d_arrow(name, start, end, radius=0.035, color='#FF3B30', strength=2.2):
    """Build a 3D shaft + cone arrow pointing from `start` to `end` in Blender."""
    import bpy
    from mathutils import Vector
    spec = arrow_spec(start, end, radius=radius, color=color)
    v0 = Vector(spec['start'])
    v1 = Vector(spec['end'])
    direction = (v1 - v0).normalized()
    quat = direction.to_track_quat('Z', 'Y')
    mat = _emissive_mat(f'{name}_Mat', color, strength=strength)

    shaft_mid = v0 + direction * (spec['shaft_len'] * 0.5)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=spec['radius'], depth=spec['shaft_len'], location=shaft_mid)
    shaft = bpy.context.active_object
    shaft.name = f'{name}_Shaft'
    shaft.rotation_mode = 'QUATERNION'
    shaft.rotation_quaternion = quat
    shaft.data.materials.append(mat)

    head_mid = v0 + direction * (spec['shaft_len'] + spec['head_len'] * 0.5)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=spec['head_radius'], radius2=0.0, depth=spec['head_len'], location=head_mid)
    head = bpy.context.active_object
    head.name = f'{name}_Head'
    head.rotation_mode = 'QUATERNION'
    head.rotation_quaternion = quat
    head.parent = shaft
    head.matrix_parent_inverse = shaft.matrix_world.inverted()
    head.data.materials.append(mat)
    return shaft


def add_dimension_ruler(name, origin, height_m, step_m=5.0, width=0.18, color='#F59E0B'):
    """Build a vertical 3D scale bar with horizontal tick markers."""
    import bpy
    spec = ruler_spec(height_m, step_m=step_m, width=width)
    ox, oy, oz = (float(v) for v in origin)
    mat = _emissive_mat(f'{name}_Mat', color, strength=1.8)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ox, oy, oz + spec['height_m'] * 0.5))
    spine = bpy.context.active_object
    spine.name = f'{name}_Spine'
    spine.scale = (spec['width'] * 0.25, spec['width'] * 0.25, spec['height_m'])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    spine.data.materials.append(mat)

    for idx, tz in enumerate(spec['ticks']):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ox + spec['width'] * 0.5, oy, oz + tz))
        tick = bpy.context.active_object
        tick.name = f'{name}_Tick_{idx}'
        tick.scale = (spec['width'], spec['width'] * 0.25, spec['width'] * 0.2)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        tick.parent = spine
        tick.matrix_parent_inverse = spine.matrix_world.inverted()
        tick.data.materials.append(mat)
    return spine
