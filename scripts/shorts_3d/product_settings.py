def configure_fast_eevee(scene, preview=False, raytracing=False):
    """EEVEE product preset (JPEG Q=94, persistent_data, 12 samples)."""
    scene.render.use_persistent_data = True
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 94
    scene.eevee.use_raytracing = raytracing
    if preview:
        scene.render.resolution_x, scene.render.resolution_y = 540, 960
        scene.eevee.taa_render_samples = 4
    else:
        scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
        scene.eevee.taa_render_samples = 12
