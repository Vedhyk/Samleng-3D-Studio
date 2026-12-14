"""Environment-calibrated lighting profiles for Samleng 3D Studio V5."""

LIGHTING_PROFILES = {
    'kitchen_daylight': {
        'key_energy': 4.2,
        'key_temp_k': 5400,
        'fill_ratio': 0.35,
        'rim_energy': 1.8,
        'world_strength': 0.9,
        'exposure': 0.1,
    },
    'product_studio': {
        'key_energy': 5.0,
        'key_temp_k': 5600,
        'fill_ratio': 0.45,
        'rim_energy': 2.5,
        'world_strength': 0.6,
        'exposure': 0.0,
    },
    'industrial_workshop': {
        'key_energy': 3.8,
        'key_temp_k': 4600,
        'fill_ratio': 0.25,
        'rim_energy': 2.2,
        'world_strength': 0.5,
        'exposure': -0.1,
    },
    'scientific_laboratory': {
        'key_energy': 4.8,
        'key_temp_k': 6200,
        'fill_ratio': 0.50,
        'rim_energy': 2.0,
        'world_strength': 0.85,
        'exposure': 0.15,
    },
    'outdoor_environment': {
        'key_energy': 6.0,
        'key_temp_k': 5200,
        'fill_ratio': 0.40,
        'rim_energy': 1.4,
        'world_strength': 1.2,
        'exposure': -0.2,
    },
    'interior_cutaway': {
        'key_energy': 3.5,
        'key_temp_k': 5000,
        'fill_ratio': 0.30,
        'rim_energy': 3.0,
        'world_strength': 0.4,
        'exposure': 0.05,
    },
    'low_light_reveal': {
        'key_energy': 2.2,
        'key_temp_k': 4200,
        'fill_ratio': 0.15,
        'rim_energy': 3.4,
        'world_strength': 0.2,
        'exposure': -0.15,
    },
}


def get_lighting_profile(name):
    """Return a copy of the named V5 lighting profile."""
    key = str(name).strip().lower()
    if key not in LIGHTING_PROFILES:
        raise KeyError(f'Unknown lighting profile: {name}')
    return dict(LIGHTING_PROFILES[key])


def apply_lighting_profile(scene, name, key_light=None, fill_light=None, rim_light=None):
    """Apply lighting energies and exposure to Blender scene lights if available."""
    profile = get_lighting_profile(name)
    scene.view_settings.exposure = profile['exposure']
    if key_light is not None:
        key_light.data.energy = profile['key_energy']
    if fill_light is not None:
        fill_light.data.energy = profile['key_energy'] * profile['fill_ratio']
    if rim_light is not None:
        rim_light.data.energy = profile['rim_energy']
    return profile
