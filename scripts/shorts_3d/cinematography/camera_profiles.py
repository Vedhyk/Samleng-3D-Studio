"""Purpose-driven camera presets for Samleng 3D Studio V5."""

CAMERA_PRESETS = {
    'hero': {
        'lens_mm': 36.0,
        'fstop': 4.5,
        'motion': 'slow_push',
        'purpose': 'Introduce the full product in context.',
    },
    'macro': {
        'lens_mm': 85.0,
        'fstop': 2.8,
        'motion': 'minimal_drift',
        'purpose': 'Isolate small mechanical parts, springs, or contacts.',
    },
    'tracking': {
        'lens_mm': 50.0,
        'fstop': 4.0,
        'motion': 'follow_target',
        'purpose': 'Follow moving water, steam, or traveling components.',
    },
    'cutaway': {
        'lens_mm': 42.0,
        'fstop': 5.6,
        'motion': 'locked_or_micro_pan',
        'purpose': 'Reveal internal cross-section and hidden mechanism.',
    },
    'locked': {
        'lens_mm': 50.0,
        'fstop': 5.6,
        'motion': 'static',
        'purpose': 'Prove true mechanical state change without camera-motion illusion.',
    },
    'comparison': {
        'lens_mm': 45.0,
        'fstop': 6.3,
        'motion': 'static_split',
        'purpose': 'Contrast two physical states (before vs after / good vs bad).',
    },
    'orbit': {
        'lens_mm': 38.0,
        'fstop': 4.5,
        'motion': 'arc_orbit',
        'purpose': 'Show 3D spatial form and depth around the hero subject.',
    },
    'match_cut': {
        'lens_mm': 50.0,
        'fstop': 4.0,
        'motion': 'aligned_transition',
        'purpose': 'Bridge exterior shell directly into aligned interior mechanism.',
    },
}


def get_camera_preset(name):
    """Return a copy of the named V5 camera preset."""
    key = str(name).strip().lower()
    if key not in CAMERA_PRESETS:
        raise KeyError(f'Unknown camera preset: {name}')
    return dict(CAMERA_PRESETS[key])


def apply_camera_preset(camera_obj, name):
    """Apply lens and DoF settings to a Blender camera object when running in bpy."""
    preset = get_camera_preset(name)
    data = camera_obj.data
    data.lens = preset['lens_mm']
    data.dof.use_dof = True
    data.dof.aperture_fstop = preset['fstop']
    return preset
