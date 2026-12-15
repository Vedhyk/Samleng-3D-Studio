"""Portrait framing with normalized shot progress and smooth transitions."""
from math import sin, cos
from mathutils import Vector


def lens(scene, target, az, elevation, width, focal=55):
    """Width at the subject plane is in model units for a portrait sensor."""
    cam = scene.camera
    cam.data.lens = focal
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.sensor_height = 36
    eye = Vector((cos(elevation)*sin(az),-cos(elevation)*cos(az),sin(elevation)))
    cam.location = Vector(target)+eye*(width*focal/(36*9/16))
    cam.rotation_euler = (-eye).to_track_quat('-Z','Y').to_euler()


def progress(f,a,b):
    return min(1,max(0,(f-a)/(b-a)))


def ease(f,a,b):
    t = progress(f,a,b)
    return t*t*(3-2*t)


def move(scene, start, end, t, preset='tracking', focus=None):
    """Interpolate (target, azimuth, elevation, width) while keeping a portrait lens."""
    from cinematography.camera_profiles import get_camera_preset
    from .motion import blend
    profile = get_camera_preset(preset)
    pivot = blend(start[0], end[0], t)
    azimuth, elevation, width = blend(start[1:], end[1:], t)
    if width <= 0:
        raise ValueError('Camera width must be positive')
    lens(scene, pivot, azimuth, elevation, width, profile['lens_mm'])
    dof = scene.camera.data.dof
    dof.use_dof = focus is not None
    if focus is not None:
        dof.focus_distance = (Vector(focus)-scene.camera.location).length
        dof.aperture_fstop = profile['fstop']
