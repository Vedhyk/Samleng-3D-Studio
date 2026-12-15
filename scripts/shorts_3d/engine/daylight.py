"""Daylight environment and palette for outdoor miniature scenes."""
from pathlib import Path
import bpy
from product_settings import configure_fast_eevee
from .materials import material


def setup_light(preview):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='BLENDER_EEVEE'
    configure_fast_eevee(s,preview)
    s.render.use_motion_blur=False
    s.render.fps=30
    s.eevee.taa_render_samples=3 if preview else 7
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=.22
    s.camera=bpy.data.objects.new('Flight',bpy.data.cameras.new('Flight'))
    s.camera.data.clip_end=1200
    s.collection.objects.link(s.camera)
    s.world=bpy.data.worlds.new('Marine')
    s.world.use_nodes=True
    tree=s.world.node_tree
    sky=tree.nodes.new('ShaderNodeTexEnvironment')
    sky.image=bpy.data.images.load(str(Path(__file__).resolve().parents[3]/'tmp/pbr_assets/sky.exr'))
    bg=tree.nodes.get('Background')
    tree.links.new(sky.outputs[0],bg.inputs[0])
    bg.inputs[1].default_value=.55
    sun=bpy.data.lights.new('Noon','SUN')
    sun.energy=3.2
    sun.angle=.09
    key=bpy.data.objects.new('Noon',sun)
    s.collection.objects.link(key)
    key.rotation_euler=(.49,-.53,-.25)
    for k,c in dict(white=(.94,.94,.87),cream=(.93,.78,.49),red=(.86,.038,.009),
                    yellow=(1,.53,.007),green=(.015,.47,.21),orange=(1,.19,.01),
                    tile=(.52,.102,.032),grey=(.34,.405,.46),ink=(.014,.027,.052),
                    tyre=(.009,.011,.016),steel=(.33,.45,.54),wood=(.46,.206,.055),
                    soil=(.28,.115,.05),deep=(.003,.135,.23),mint=(.16,.76,.82),
                    leaf=(.12,.37,.038),pine=(.022,.156,.052),lime=(.34,.56,.058),
                    blue=(.012,.165,.55),sail=(1,.055,.008)).items():
        material(k,c,.27 if k in ('red','blue','yellow','steel') else .55,.45 if k=='steel' else 0)
    material('glass',(.018,.071,.11),.15,.35)
    material('concrete',(.63,.61,.55),grain=2.1)
    material('grass',(.25,.464,.054),grain=.55)
    material('lake',(.012,.34,.45),.21,.16,grain=1.75)
    material('road',(.058,.065,.075),grain=6)
    material('water',(.006,.36,.51),.28,0,.22)
    material('lamp',(1,.75,.36),emit=4)
    material('brake',(1,.012,.001),emit=1.4)
    return s
