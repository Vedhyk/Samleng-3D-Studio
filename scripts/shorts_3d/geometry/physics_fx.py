"""Reusable Blender 5.x physics FX specs and scene builders (rigid body & particles)."""

PARTICLE_PRESETS = {
    'splash': {
        'count': 180,
        'lifetime': 28,
        'normal_factor': 3.6,
        'factor_random': 1.4,
        'gravity': 1.0,
        'particle_size': 0.045,
        'color': (0.88, 0.96, 1.0, 1.0),
    },
    'dust': {
        'count': 140,
        'lifetime': 36,
        'normal_factor': 1.5,
        'factor_random': 1.2,
        'gravity': 0.12,
        'particle_size': 0.08,
        'color': (0.76, 0.72, 0.66, 1.0),
    },
    'smoke': {
        'count': 120,
        'lifetime': 48,
        'normal_factor': 1.8,
        'factor_random': 0.7,
        'gravity': -0.25,
        'particle_size': 0.14,
        'color': (0.28, 0.28, 0.30, 1.0),
    },
    'fire': {
        'count': 160,
        'lifetime': 22,
        'normal_factor': 2.4,
        'factor_random': 0.9,
        'gravity': -0.45,
        'particle_size': 0.09,
        'color': (1.0, 0.38, 0.06, 1.0),
    },
    'spark': {
        'count': 90,
        'lifetime': 18,
        'normal_factor': 4.2,
        'factor_random': 1.8,
        'gravity': 0.85,
        'particle_size': 0.025,
        'color': (1.0, 0.78, 0.22, 1.0),
    },
}


def particle_burst_spec(kind, frame_start=1, frame_end=15, scale=1.0):
    """Return validated particle burst specification for splash, dust, smoke, fire, or spark."""
    key = str(kind).strip().lower()
    if key not in PARTICLE_PRESETS:
        raise KeyError(f'Unknown particle FX preset: {kind}')
    if frame_end < frame_start:
        raise ValueError('frame_end must be >= frame_start')
    spec = dict(PARTICLE_PRESETS[key])
    spec.update({
        'kind': key,
        'frame_start': int(frame_start),
        'frame_end': int(frame_end),
        'particle_size': round(spec['particle_size'] * float(scale), 4),
        'normal_factor': round(spec['normal_factor'] * float(scale), 4),
    })
    return spec


def debris_collapse_spec(start_frame, end_frame, mass=12.0, friction=0.65, restitution=0.15):
    """Return validated Bullet Rigid Body collapse configuration."""
    if end_frame <= start_frame:
        raise ValueError('end_frame must be > start_frame')
    return {
        'start_frame': int(start_frame),
        'end_frame': int(end_frame),
        'mass': float(mass),
        'friction': float(friction),
        'restitution': float(restitution),
    }


def add_particle_burst(name, kind, location=(0.0, 0.0, 0.0), radius=0.4, frame_start=1, frame_end=15, scale=1.0):
    """Create a Blender particle burst emitter with shaded icosphere droplets/puffs."""
    import bpy
    spec = particle_burst_spec(kind, frame_start=frame_start, frame_end=frame_end, scale=scale)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=spec['particle_size'], location=(0, 0, -50))
    proto = bpy.context.active_object
    proto.name = f'{name}_Proto'
    mat = bpy.data.materials.new(name=f'{name}_Mat')
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = spec['color']
        bsdf.inputs['Roughness'].default_value = 0.35 if spec['kind'] == 'splash' else 0.78
        if spec['kind'] in ('fire', 'spark'):
            bsdf.inputs['Emission Color'].default_value = spec['color']
            bsdf.inputs['Emission Strength'].default_value = 4.5
    proto.data.materials.append(mat)

    bpy.ops.mesh.primitive_circle_add(vertices=16, radius=radius, fill_type='NGON', location=location)
    emitter = bpy.context.active_object
    emitter.name = name
    emitter.hide_render = False
    mod = emitter.modifiers.new(name=f'{name}_FX', type='PARTICLE_SYSTEM')
    ps = mod.particle_system.settings
    ps.count = spec['count']
    ps.frame_start = spec['frame_start']
    ps.frame_end = spec['frame_end']
    ps.lifetime = spec['lifetime']
    ps.normal_factor = spec['normal_factor']
    ps.factor_random = spec['factor_random']
    ps.effector_weights.gravity = spec['gravity']
    ps.render_type = 'OBJECT'
    ps.instance_object = proto
    ps.particle_size = 1.0
    ps.size_random = 0.45
    return emitter


def add_debris_collapse(objs, start_frame, end_frame, ground_objs=(), mass=12.0, bake=True):
    """Attach Bullet Rigid Body physics to `objs` over `ground_objs` and optionally bake to keyframes."""
    import bpy
    spec = debris_collapse_spec(start_frame, end_frame, mass=mass)
    scene = bpy.context.scene
    if not scene.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    rbw = scene.rigidbody_world
    rbw.point_cache.frame_start = spec['start_frame']
    rbw.point_cache.frame_end = spec['end_frame']

    for g in ground_objs:
        bpy.context.view_layer.objects.active = g
        g.select_set(True)
        if not g.rigid_body:
            bpy.ops.rigidbody.object_add(type='PASSIVE')
        g.rigid_body.friction = spec['friction']
        g.rigid_body.restitution = spec['restitution']
        g.select_set(False)

    for obj in objs:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        if not obj.rigid_body:
            bpy.ops.rigidbody.object_add(type='ACTIVE')
        obj.rigid_body.mass = spec['mass']
        obj.rigid_body.friction = spec['friction']
        obj.rigid_body.restitution = spec['restitution']
        obj.select_set(False)

    if bake and objs:
        bpy.ops.object.select_all(action='DESELECT')
        for obj in objs:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.rigidbody.bake_to_keyframes(frame_start=spec['start_frame'], frame_end=spec['end_frame'])
    return spec
