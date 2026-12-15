"""Materials, lighting, and world setup for the Jewel Changi Rain Vortex explainer."""
import math
from pathlib import Path
import bpy
from product_settings import configure_fast_eevee

PBR_DIR = Path(__file__).resolve().parents[2] / 'tmp' / 'pbr_assets'


def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in {
        e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items
    } else 'BLENDER_EEVEE'
    scene.render.fps = 30
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 92
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.05
    return scene


def setup_world(scene):
    world = bpy.data.worlds.new('JewelWorld')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 0.85
    sky_path = PBR_DIR / 'sky.exr'
    if sky_path.exists():
        tex = nt.nodes.new('ShaderNodeTexEnvironment')
        tex.image = bpy.data.images.load(str(sky_path), check_existing=True)
        nt.links.new(tex.outputs['Color'], bg.inputs['Color'])
    else:
        sky = nt.nodes.new('ShaderNodeTexSky')
        sky.sky_type = 'NISHITA'
        sky.sun_elevation = math.radians(38)
        nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    return bg


def setup_lighting(scene, preview=False):
    configure_fast_eevee(scene, preview=preview, raytracing=False)
    scene.render.use_motion_blur = False
    scene.eevee.taa_render_samples = 4 if preview else 8

    bg = setup_world(scene)

    sun_data = bpy.data.lights.new('TropicalSun', 'SUN')
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.96, 0.90)
    sun_data.angle = math.radians(2.5)
    sun = bpy.data.objects.new('TropicalSun', sun_data)
    sun.rotation_euler = (math.radians(48), math.radians(16), math.radians(-32))
    scene.collection.objects.link(sun)

    key_data = bpy.data.lights.new('VortexKey', 'AREA')
    key_data.energy = 2400.0
    key_data.size = 12.0
    key_data.color = (0.86, 0.96, 1.0)
    key = bpy.data.objects.new('VortexKey', key_data)
    key.location = (0.0, -2.0, 36.0)
    scene.collection.objects.link(key)

    fill_data = bpy.data.lights.new('GardenFill', 'AREA')
    fill_data.energy = 1100.0
    fill_data.size = 22.0
    fill_data.color = (1.0, 0.92, 0.80)
    fill = bpy.data.objects.new('GardenFill', fill_data)
    fill.location = (18.0, -24.0, 14.0)
    fill.rotation_euler = (math.radians(65), 0.0, math.radians(35))
    scene.collection.objects.link(fill)

    rim_data = bpy.data.lights.new('BasementLight', 'AREA')
    rim_data.energy = 900.0
    rim_data.size = 14.0
    rim_data.color = (0.72, 0.92, 1.0)
    rim = bpy.data.objects.new('BasementLight', rim_data)
    rim.location = (0.0, -14.0, -6.5)
    rim.rotation_euler = (math.radians(78), 0.0, 0.0)
    scene.collection.objects.link(rim)

    cam_data = bpy.data.cameras.new('MainCam')
    cam_data.lens = 30.0
    cam_data.clip_start = 0.2
    cam_data.clip_end = 450.0
    cam = bpy.data.objects.new('MainCam', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    return {'bg': bg, 'sun': sun, 'vortex_key': key, 'fill': fill, 'basement_light': rim, 'cam': cam}


def _bsdf_mat(name, color, roughness=0.5, metallic=0.0, alpha=1.0, transmission=0.0, emission=None, emission_strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    if 'Alpha' in bsdf.inputs:
        bsdf.inputs['Alpha'].default_value = alpha
    if 'Transmission Weight' in bsdf.inputs:
        bsdf.inputs['Transmission Weight'].default_value = transmission
    if emission and 'Emission Color' in bsdf.inputs:
        bsdf.inputs['Emission Color'].default_value = (*emission, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emission_strength
    if alpha < 1.0:
        mat.blend_method = 'BLEND' if hasattr(mat, 'blend_method') else 'HASHED'
    return mat


def _waterfall_mat(name, color, alpha=0.72, emission_strength=0.55):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    if 'Emission Color' in bsdf.inputs:
        bsdf.inputs['Emission Color'].default_value = (*color, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emission_strength
    tex = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (6.0, 6.0, 0.25)
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 3.2
    noise.inputs['Detail'].default_value = 4.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (alpha * 0.45, alpha * 0.45, alpha * 0.45, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (min(0.95, alpha * 1.25), min(0.95, alpha * 1.25), min(0.95, alpha * 1.25), 1.0)
    nt.links.new(tex.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Alpha'])
    if hasattr(mat, 'blend_method'):
        mat.blend_method = 'BLEND'
    return mat


def make_materials():
    mats = {
        'steel': _bsdf_mat('SteelDiagrid', (0.22, 0.25, 0.28), roughness=0.34, metallic=0.88),
        'aluminum': _bsdf_mat('BrushedAlum', (0.68, 0.71, 0.74), roughness=0.28, metallic=0.92),
        'glass_dome': _bsdf_mat('GlassDome', (0.72, 0.89, 0.96), roughness=0.06, alpha=0.22),
        'acrylic': _bsdf_mat('ClearAcrylic', (0.85, 0.96, 1.0), roughness=0.05, alpha=0.30),
        'concrete': _bsdf_mat('ConcreteSlab', (0.48, 0.49, 0.50), roughness=0.82),
        'concrete_dark': _bsdf_mat('ConcreteBasement', (0.23, 0.25, 0.27), roughness=0.86),
        'terrace': _bsdf_mat('TerraceStone', (0.74, 0.67, 0.58), roughness=0.72),
        'soil': _bsdf_mat('PlanterSoil', (0.18, 0.13, 0.09), roughness=0.95),
        'foliage_a': _bsdf_mat('FoliageDeep', (0.09, 0.34, 0.14), roughness=0.68),
        'foliage_b': _bsdf_mat('FoliageBright', (0.19, 0.48, 0.18), roughness=0.62),
        'water_core': _waterfall_mat('WaterCore', (0.42, 0.84, 0.98), alpha=0.72, emission_strength=0.45),
        'water_mist': _waterfall_mat('WaterMist', (0.85, 0.96, 1.0), alpha=0.42, emission_strength=0.65),
        'water_pool': _bsdf_mat('WaterPool', (0.12, 0.52, 0.72), roughness=0.08, alpha=0.84),
        'flood_water': _bsdf_mat('FloodWater', (0.16, 0.55, 0.74), roughness=0.12, alpha=0.78),
        'pipe_supply': _bsdf_mat('PipeSupply', (0.14, 0.56, 0.88), roughness=0.32, metallic=0.35),
        'pipe_overflow': _bsdf_mat('PipeOverflow', (0.90, 0.48, 0.14), roughness=0.36, metallic=0.30),
        'pump_body': _bsdf_mat('PumpBody', (0.15, 0.34, 0.54), roughness=0.35, metallic=0.72),
        'pulse_glow': _bsdf_mat('PulseGlow', (0.25, 0.92, 1.0), roughness=0.15, emission=(0.25, 0.92, 1.0), emission_strength=3.2),
        'train_body': _bsdf_mat('SkytrainBody', (0.90, 0.92, 0.94), roughness=0.22, metallic=0.15),
        'train_stripe': _bsdf_mat('SkytrainStripe', (0.86, 0.22, 0.16), roughness=0.28),
        'train_glass': _bsdf_mat('SkytrainGlass', (0.10, 0.15, 0.20), roughness=0.08, metallic=0.2),
        'air_warm': _bsdf_mat('AirWarm', (1.0, 0.52, 0.16), roughness=0.25, alpha=0.80,
                              emission=(1.0, 0.45, 0.12), emission_strength=1.2),
        'air_cool': _bsdf_mat('AirCool', (0.18, 0.78, 1.0), roughness=0.25, alpha=0.85,
                              emission=(0.18, 0.78, 1.0), emission_strength=1.4),
        'person_shirt': _bsdf_mat('PersonShirt', (0.88, 0.32, 0.22), roughness=0.65),
        'person_dark': _bsdf_mat('PersonDark', (0.16, 0.18, 0.22), roughness=0.70),
        'rain_streak': _bsdf_mat('RainStreak', (0.76, 0.90, 1.0), roughness=0.15, alpha=0.42,
                                 emission=(0.65, 0.86, 1.0), emission_strength=0.75),
    }
    return mats


def ensure_group(name, parent=None):
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_type = 'PLAIN_AXES'
    bpy.context.scene.collection.objects.link(empty)
    if parent is not None:
        empty.parent = parent
    return empty


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    return obj
