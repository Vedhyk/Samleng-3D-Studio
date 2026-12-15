"""Parameterized Blender GLB export & param resolution.

Adapted from Pascal Editor's `packages/geometry-script/bpy/runner.py`
(`param_specs`, `resolve_params`, `carry_viewport_colors`, `export_glb`).
"""
import math
from pathlib import Path


def param_specs(raw):
    """Normalize a PARAMS dict into typed parameter descriptors."""
    if raw is None:
        return []
    if not isinstance(raw, dict):
        raise ValueError('PARAMS must be a dict of {id: default | {default, min, max, step}}')
    specs = []
    for key, spec in raw.items():
        described = isinstance(spec, dict)
        value = spec.get('default', spec.get('value')) if described else spec
        if isinstance(value, bool):
            kind = 'boolean'
        elif isinstance(value, (int, float)):
            if not math.isfinite(value):
                raise ValueError(f'Param "{key}" default is not finite')
            kind = 'number'
        elif isinstance(value, str):
            kind = 'string'
        else:
            raise ValueError(f'Param "{key}" needs a number, boolean, or string default')
        entry = {'id': str(key), 'kind': kind, 'default': value}
        if described:
            for field in ('label', 'min', 'max', 'step', 'unit', 'options'):
                if spec.get(field) is not None:
                    entry[field] = spec[field]
        specs.append(entry)
    return specs


def _same_kind(value, kind):
    if kind == 'boolean':
        return isinstance(value, bool)
    if kind == 'number':
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, str)


def resolve_params(specs, overrides=None):
    """Resolve parameter values against overrides with clamping and option checks."""
    overrides = overrides or {}
    values = {}
    for spec in specs:
        override = overrides.get(spec['id'])
        value = override if _same_kind(override, spec['kind']) else spec['default']
        options = spec.get('options')
        if isinstance(value, str) and options and value not in options:
            value = spec['default']
        if spec['kind'] == 'number':
            if not math.isfinite(value):
                value = spec['default']
            if spec.get('min') is not None:
                value = max(spec['min'], value)
            if spec.get('max') is not None:
                value = min(spec['max'], value)
        values[spec['id']] = value
    return values


def carry_viewport_colors(bpy):
    """Sync viewport diffuse_color into Principled BSDF Base Color when unlinked."""
    for material in bpy.data.materials:
        tree = material.node_tree
        nodes = tree.nodes if tree else ()
        bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf is None:
            continue
        base = bsdf.inputs['Base Color']
        untouched = all(abs(c - 0.8) < 1e-6 for c in base.default_value[:3])
        viewport = tuple(material.diffuse_color)
        if not base.is_linked and untouched and viewport[:3] != (0.8, 0.8, 0.8):
            base.default_value = viewport


def export_scene_glb(bpy, path):
    """Export the active Blender scene as a clean Y-up GLB for WebGL preview."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    carry_viewport_colors(bpy)
    bpy.ops.export_scene.gltf(
        filepath=str(target),
        export_format='GLB',
        use_selection=False,
        use_visible=False,
        export_apply=True,
        export_yup=True,
        export_extras=True,
        export_lights=True,
        export_cameras=False,
        export_materials='EXPORT',
        export_image_format='NONE',
        export_animations=True,
    )
    return target
