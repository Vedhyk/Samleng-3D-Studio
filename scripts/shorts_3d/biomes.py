"""Drop-in 1-line reusable 3D biome backdrops for ANY Samleng V3 Shorts topic."""
import math
import random
import bpy
from build_world import box, cyl, mesh
from pool_materials import make_pbr_mat


def add_suburban_yard(M):
    """Lush residential lawn, cedar privacy fence, shrubs, and corner shade trees."""
    box('YardLawn', (32, 24, 0.2), (0, 6.0, -0.1), M['grass'])
    leaf_m = make_pbr_mat('yard_leaf', None, '#2F6E3B', roughness=0.78)
    bark_m = make_pbr_mat('yard_bark', None, '#4E3829', roughness=0.88)
    fence_m = M.get('wood') or make_pbr_mat('yard_fence', None, '#7A5B3E', roughness=0.75)
    for i in range(8):
        box(f'FenceSlat_{i}', (18, 0.06, 0.14), (0, 3.6, 0.22 + i * 0.17), fence_m)
    for x, y, h in [(-4.4, 2.2, 3.2), (4.5, 2.4, 3.5), (-3.2, 4.8, 4.1), (3.4, 4.9, 3.9)]:
        cyl('YardTrunk', 0.12, h * 0.5, (x, y, h * 0.25), bark_m)
        for dx, dy, dz, r in [(0, 0, h * 0.68, 0.85), (-0.42, 0.1, h * 0.55, 0.62), (0.42, -0.1, h * 0.58, 0.60)]:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=(x + dx, y + dy, dz))
            bpy.context.object.data.materials.append(leaf_m)


def add_arctic_forest(M):
    """Snowy Arctic terrain + snow-dusted evergreen pine forest."""
    snow_m = M.get('snow') or make_pbr_mat('bio_snow', None, '#EEF6FF', roughness=0.58)
    pine_m = make_pbr_mat('bio_pine', None, '#1D4D3E', roughness=0.82)
    bark_m = make_pbr_mat('bio_bark', None, '#4A3728', roughness=0.88)
    box('ArcticGround', (34, 26, 0.4), (0, 6.5, -0.2), snow_m)
    for x, y, h in [(-3.8, 2.8, 3.5), (3.6, 2.9, 3.7), (-2.6, 4.6, 4.2), (2.8, 4.8, 4.4), (-5.0, 5.6, 4.6), (4.9, 5.4, 4.5)]:
        cyl('PineTrunk', 0.11, h * 0.45, (x, y, h * 0.22), bark_m)
        for tier in range(3):
            z, r = h * (0.36 + tier * 0.24), (1.05 - tier * 0.26) * (h / 3.8)
            bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=r, depth=h * 0.34, location=(x, y, z))
            bpy.context.object.data.materials.append(pine_m)
            bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=r * 0.78, depth=h * 0.16, location=(x, y, z + h * 0.11))
            bpy.context.object.data.materials.append(snow_m)


def add_city_skyline(M):
    """Clean stylized urban plaza + surrounding mid-rise & skyscraper silhouettes."""
    road_m = make_pbr_mat('city_road', None, '#2E343D', roughness=0.72)
    bldg_m = make_pbr_mat('city_bldg', None, '#B9C4D0', roughness=0.55)
    glass_m = make_pbr_mat('city_glass', None, '#345873', metallic=0.3, roughness=0.18)
    box('CityPlaza', (36, 28, 0.2), (0, 6.0, -0.1), road_m)
    rng = random.Random(512)
    for x, y, w, d, h in [(-5.8, 5.5, 2.4, 2.4, 7.5), (5.8, 5.5, 2.6, 2.4, 8.2),
                          (-3.4, 8.5, 2.8, 2.6, 10.5), (3.6, 8.8, 2.6, 2.6, 9.4), (0.0, 11.2, 3.2, 2.8, 12.0)]:
        box('BgTower', (w, d, h), (x, y, h * 0.5), bldg_m)
        for z in range(1, int(h), 2):
            box('BgWinBand', (w + 0.04, d + 0.04, 0.75), (x, y, z + 0.4), glass_m)


def add_clean_studio(M, color='#1C2430'):
    """Minimalist studio floor + curved backdrop for appliances, gadgets, food & How-It-Works topics."""
    floor_m = make_pbr_mat('studio_floor', None, color, roughness=0.42)
    back_m = make_pbr_mat('studio_back', None, '#151B24', roughness=0.65)
    box('StudioFloor', (24, 24, 0.2), (0, 0, -0.1), floor_m)
    box('StudioWall', (24, 0.2, 16), (0, 5.5, 7.8), back_m)


def kitchen_set(m):
    """Ceramic backsplash, timber counter, inset cabinetry and asymmetric practicals."""
    from build_world import turned
    wood=make_pbr_mat('kitchen_wood','wood','#AA7752',scale=.6,roughness=.42)
    box('Counter',(16,9,.2),(0,0,-.1),wood,.018)
    box('Grout',(15,.15,10),(0,2.25,2),m['rim'])
    for j in range(7):
        for i in range(-5,6):
            box('Tile',(1.05,.055,.49),(i*1.06+j%2*.53,2.16,j*.50+.25),m['tile'],.012)
    for i in range(-3,4):
        x=i*1.35
        box('Cupboard',(1.34,.7,3),(x,1.86,3.36),m['teal'],.028)
        box('Trim',(1.33,.06,.035),(x,1.51,1.9),m['gold'],.009)
        box('Door grip',(.29,.05,.025),(x,1.48,2.05),m['gold'],.009)
    for x,h in [(-1.55,.72),(-1.13,.52),(1.48,.83)]:
        jar=turned('Stoneware',[(.001,.01),(.19,.01),(.19,h-.12),(.15,h-.07),(.15,h),(.001,h)],m['ivory'])
        jar.location=(x,1.38,0)
        cyl('Cork',.155,.055,(x,1.38,h+.02),wood)
    from mathutils import Vector
    for loc,energy,size,color in [((-3,-4,5),460,4,(1,.89,.76)),((3,-2,2),240,3,(.72,.86,1)),((0,1,3),250,2,(1,.95,.88))]:
        light=bpy.data.lights.new('Softbox','AREA')
        light.energy,light.size,light.color=energy,size,color
        obj=bpy.data.objects.new('Softbox',light)
        bpy.context.scene.collection.objects.link(obj)
        obj.location=loc
        obj.rotation_euler=(Vector((0,0,.6))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
