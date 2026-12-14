"""Multi-subject V5 benchmark validator across 5 engineering domains."""
import json
from pathlib import Path

from cinematography import get_camera_preset, get_lighting_profile
from creative_director import validate_creative_brief
from materials import get_material_preset

HERE = Path(__file__).resolve().parent

SUBJECT_BENCHMARKS = {
    'rice_cooker': {
        'domain': 'Thermal mechanism',
        'environment_theme': 'home_kitchen_teal',
        'plan': HERE / 'rice_v4.json',
        'camera_preset': 'cutaway',
        'lighting_profile': 'kitchen_daylight',
        'materials': ['brushed_steel', 'anodized_dark', 'clear_water'],
    },
    'gearbox': {
        'domain': 'Mechanical motion',
        'environment_theme': 'industrial_panel',
        'plan': HERE / 'gear_demo.json',
        'camera_preset': 'locked',
        'lighting_profile': 'product_studio',
        'materials': ['machined_brass', 'brushed_steel'],
    },
    'coffee_machine': {
        'domain': 'Fluid system',
        'environment_theme': 'espresso_cafe_bar',
        'brief': HERE / 'episodes' / 'coffee_machine' / 'brief.json',
    },
    'refrigerator': {
        'domain': 'Heat transfer',
        'environment_theme': 'minimalist_oak_kitchen',
        'brief': HERE / 'episodes' / 'refrigerator' / 'brief.json',
    },
    'washing_machine': {
        'domain': 'Rotational motion',
        'environment_theme': 'laundry_terrazzo',
        'brief': HERE / 'episodes' / 'washing_machine' / 'brief.json',
    },
}


def validate_subject(name):
    """Validate that a benchmark subject has valid V5 creative, camera, lighting, and material specs."""
    if name not in SUBJECT_BENCHMARKS:
        raise KeyError(f'Unknown benchmark subject: {name}')
    spec = SUBJECT_BENCHMARKS[name]
    if 'brief' in spec:
        data = json.loads(spec['brief'].read_text())
        validate_creative_brief(data['creative_brief'])
        cam = get_camera_preset(data['camera_preset'])
        light = get_lighting_profile(data['lighting_profile'])
        mats = [get_material_preset(m) for m in data['materials']]
    else:
        plan_data = json.loads(spec['plan'].read_text())
        if not plan_data.get('events') or not plan_data.get('production', {}).get('checks'):
            raise ValueError(f'Plan for {name} missing events or checks')
        cam = get_camera_preset(spec['camera_preset'])
        light = get_lighting_profile(spec['lighting_profile'])
        mats = [get_material_preset(m) for m in spec['materials']]
    return {
        'subject': name,
        'domain': spec['domain'],
        'environment_theme': spec['environment_theme'],
        'camera_lens_mm': cam['lens_mm'],
        'lighting_key_energy': light['key_energy'],
        'material_count': len(mats),
        'ready': True,
    }


def run_benchmark():
    """Validate all 5 V5 benchmark subjects and enforce unique environment themes."""
    results = [validate_subject(name) for name in SUBJECT_BENCHMARKS]
    themes = [r['environment_theme'] for r in results]
    if len(set(themes)) != len(themes):
        raise ValueError(f'Duplicate environment_theme across subjects: {themes}')
    return {'subject_count': len(results), 'all_ready': all(r['ready'] for r in results), 'subjects': results}
