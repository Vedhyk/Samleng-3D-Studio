"""Cutaway 9-bar espresso extraction builder (Rice Cooker V4 kitchen standard + V5 QA)."""
import json
import math
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_world import box, cyl, legend, tube
from cinematography import apply_camera_preset
from environments import build_espresso_cafe_bar
from lookdev import product_camera
from materials import build_principled_material
from pool_materials import appliance_palette
from product_settings import configure_fast_eevee
from scene_qa import require_visible


def _clamp01(x):
    return max(0.0, min(1.0, x))


def setup(preview):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    s.render.fps = 30
    configure_fast_eevee(s, preview)
    s.render.use_motion_blur = False
    s.world = bpy.data.worlds.new('Daylight')
    s.world.color = (0.27, 0.31, 0.37)
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.camera = bpy.data.objects.new('CutawayCam', bpy.data.cameras.new('CutawayCam'))
    s.collection.objects.link(s.camera)
    apply_camera_preset(s.camera, 'cutaway')

    m = appliance_palette()
    build_espresso_cafe_bar(m)

    steel = build_principled_material('V5Steel', 'brushed_steel')
    brass = build_principled_material('V5Brass', 'machined_brass')
    dark = build_principled_material('V5Dark', 'anodized_dark')
    glass = build_principled_material('V5Glass', 'borosilicate_glass')
    coffee = build_principled_material('V5Coffee', 'coffee_liquid')
    water_mat = build_principled_material('V5Water', 'clear_water')

    # Espresso machine grounded on dark walnut cafe counter (z = 0.0)
    box('MachineBase', (1.28, 0.92, 0.12), (0.0, 0.08, 0.06), dark, 0.025)
    box('DripTray', (1.06, 0.44, 0.06), (0.0, -0.18, 0.14), steel, 0.015)
    box('BackHousing', (1.22, 0.56, 1.48), (0.0, 0.24, 0.84), dark, 0.04)
    box('BrassTrim', (1.24, 0.58, 0.045), (0.0, 0.23, 1.53), brass, 0.012)
    box('TopCap', (1.26, 0.62, 0.08), (0.0, 0.22, 1.59), steel, 0.02)
    box('HeadHousing', (1.08, 0.36, 0.58), (0.0, -0.04, 1.24), steel, 0.03)
    box('CutawayRecess', (0.76, 0.18, 0.64), (0.0, -0.10, 0.88), dark, 0.02)

    # Pressure gauge (mounted on upper grouphead)
    cyl('GaugeBezel', 0.21, 0.06, (0.0, -0.22, 1.30), brass, (90, 0, 0))
    cyl('GaugeDial', 0.17, 0.03, (0.0, -0.24, 1.30), m['white'], (90, 0, 0))
    pivot = bpy.data.objects.new('GaugePivot', None)
    pivot.location = (0.0, -0.26, 1.30)
    s.collection.objects.link(pivot)
    needle = box('GaugeNeedle', (0.028, 0.018, 0.135), (0.0, 0.0, 0.055), m['ferrite'], 0.005)
    needle.parent = pivot
    legend('GaugeLabel', '9 BAR', (0.0, -0.23, 1.04), 0.065, m['white'])

    # Brass portafilter cutaway + coffee puck + pressurized water front + handle
    cyl('PortafilterBasket', 0.22, 0.18, (0.0, -0.16, 0.78), brass, (0, 0, 0))
    tube('PortafilterHandle', [(0.20, -0.16, 0.78), (0.64, -0.22, 0.78)], 0.038, dark)
    cyl('CoffeePuck', 0.19, 0.09, (0.0, -0.17, 0.74), dark, (0, 0, 0))
    water = cyl('WaterFront', 0.18, 0.07, (0.0, -0.17, 0.90), water_mat, (0, 0, 0))

    # Espresso stream + cutaway glass cup on drip tray + rising coffee + crema layer
    stream = cyl('EspressoStream', 0.024, 0.26, (0.0, -0.18, 0.54), coffee, (0, 0, 0))
    box('CupBack', (0.48, 0.05, 0.36), (0.0, 0.04, 0.36), glass, 0.015)
    box('CupBase', (0.48, 0.30, 0.04), (0.0, -0.10, 0.19), glass, 0.01)
    liq = cyl('CoffeeBody', 0.20, 0.05, (0.0, -0.18, 0.23), coffee, (0, 0, 0))
    crema = cyl('CremaLayer', 0.20, 0.045, (0.0, -0.18, 0.27), m['gold'], (0, 0, 0))

    return s, {'pivot': pivot, 'needle': needle, 'water': water, 'stream': stream, 'liq': liq, 'crema': crema}


def evaluate(s, parts, f, e):
    s.frame_set(f)
    p_t = _clamp01((f - e['pump'] + 2) / 28.0)
    parts['pivot'].rotation_euler.y = math.radians(-60.0 + 120.0 * p_t)

    w_t = _clamp01((f - e['extract'] + 10) / 70.0)
    parts['water'].location.z = 0.90 - 0.16 * w_t
    parts['stream'].scale.z = 0.1 + 0.9 * _clamp01((f - e['extract'] + 2) / 18.0)

    c_t = _clamp01((f - e['crema'] + 15) / 55.0)
    parts['liq'].scale.z = 0.4 + 3.4 * c_t
    parts['liq'].location.z = 0.23 + 0.08 * c_t
    parts['crema'].location.z = parts['liq'].location.z + 0.025 + 0.08 * c_t

    cam_t = _clamp01(f / 180.0)
    cam_t = cam_t * cam_t * (3.0 - 2.0 * cam_t)
    product_camera(s, (0.45 * (1.0 - cam_t), -3.75, 0.96 - 0.08 * cam_t), (0.0, 0.0, 0.84), 2.05 - 0.18 * cam_t)
    bpy.context.view_layer.update()


def main():
    source, folder, selection, *opts = sys.argv[sys.argv.index('--') + 1:]
    plan = json.loads(Path(source).read_text())
    e = plan['events']
    s, parts = setup('--preview' in opts)
    s.frame_end = plan['frames']
    for f in [1, *e.values(), s.frame_end]:
        evaluate(s, parts, f, e)
        require_visible(s, parts['needle'])
        require_visible(s, parts['crema'])
    for f in json.loads(Path(selection).read_text()):
        evaluate(s, parts, f, e)
        s.render.filepath = str(Path(folder) / f'frame_{f:04d}.jpg')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
