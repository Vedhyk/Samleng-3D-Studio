"""Lookdev, Safe-Zone Auto-Framing & Callout utilities (MIT patterns from blender-shorts-agent &
blender-procedural-animation-skill):
1. Anti-plastic procedural micro-roughness + subtle surface bump
2. OBJECT-linked Add Shader part glow with culprit heartbeat pulse (50% <-> 100%)
3. Automatic 3D bounding-box camera framing (frame_objects) so subjects never clip
4. Frame-1 motion check (check_motion_at_frame_1), studio rim light & .blend saver."""
import math
import bpy
from mathutils import Vector
from build_world import keys
from pool_materials import hex_rgba


def apply_anti_plastic(mat, base_rough=0.52, variation=0.14, bump_strength=0.04, scale=18.0):
    """Break up sterile flat CG look with procedural micro-roughness & fine surface grain."""
    if not mat or not mat.use_nodes:
        return mat
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bsdf:
        return mat
    tex_coord = nt.nodes.new('ShaderNodeTexCoord')
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 6.0
    noise.inputs['Roughness'].default_value = 0.6
    nt.links.new(tex_coord.outputs['Object'], noise.inputs['Vector'])
    if not bsdf.inputs['Roughness'].is_linked:
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.25, 0.75
        mr.inputs['To Min'].default_value = max(0.05, base_rough - variation)
        mr.inputs['To Max'].default_value = min(0.95, base_rough + variation)
        nt.links.new(noise.outputs['Fac'], mr.inputs['Value'])
        nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    if not bsdf.inputs['Normal'].is_linked and bump_strength > 0:
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = bump_strength, 0.012
        nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def pulse_part_glow(obj, start_f, end_f, color='#25F4FF', strength=4.2, culprit=False, ramp=6):
    """OBJECT-linked Add Shader + Emission highlight (preserves existing shader glow; pulses if culprit=True)."""
    if not obj or not getattr(obj, 'material_slots', None) or not obj.material_slots[0].material:
        return obj
    slot = obj.material_slots[0]
    mat = slot.material.copy()
    mat.name = f'{obj.name}_CalloutMat'
    slot.link = 'OBJECT'
    slot.material = mat
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not out or not out.inputs['Surface'].is_linked:
        return obj
    orig_sock = out.inputs['Surface'].links[0].from_socket
    add = nt.nodes.new('ShaderNodeAddShader')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = hex_rgba('#FF3322' if culprit else color)
    nt.links.new(orig_sock, add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs['Surface'])
    pts = [(1, 0.0), (max(1, start_f - ramp), 0.0), (start_f, strength)]
    if culprit and end_f - start_f > 20:
        for f in range(start_f + 12, end_f - ramp, 12):
            pts.append((f, strength * (0.45 if ((f - start_f) // 12) % 2 else 1.0)))
    pts.extend([(max(start_f + 1, end_f - ramp), strength), (end_f, 0.0)])
    keys(em.inputs['Strength'], 'default_value', *pts)
    return obj


def frame_objects(cam, target_obj, objs, direction=(0.25, -1.0, 0.48), fill=0.68, min_z=0.35):
    """Auto-position camera from world-space bounding box of `objs` so they sit cleanly in vertical safe zone."""
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    if not pts:
        return
    min_v = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    max_v = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (min_v + max_v) * 0.5
    radius = max(0.3, (max_v - min_v).length * 0.5)
    fov = min(cam.data.angle_x, cam.data.angle_y)
    dist = (radius / max(0.15, math.tan(fov * 0.5))) / max(0.3, fill)
    pos = center + Vector(direction).normalized() * dist
    pos.z = max(min_z, pos.z)
    cam.location, target_obj.location = pos, center
    return pos, center


def check_motion_at_frame_1(scene, first=1):
    """Return names of objects/camera that move between frame `first` and `first + 1` ([] = static opening)."""
    orig = scene.frame_current
    snaps = []
    for f in (first, first + 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        snaps.append({o.name: tuple(round(v, 4) for row in o.evaluated_get(dg).matrix_world for v in row)
                      for o in scene.objects if o.type in ('MESH', 'CAMERA', 'ARMATURE')})
    scene.frame_set(orig)
    return sorted(k for k in snaps[0] if k in snaps[1] and snaps[0][k] != snaps[1][k])


def add_rim_light(scene, location=(-3.8, 3.6, 3.4), color=(0.82, 0.90, 1.0), energy=140.0):
    ldata = bpy.data.lights.new('StudioRim', 'AREA')
    ldata.shape, ldata.size, ldata.size_y = 'RECTANGLE', 3.2, 1.8
    ldata.color, ldata.energy = color, energy
    obj = bpy.data.objects.new('StudioRim', ldata)
    obj.location, obj.rotation_euler = location, (1.15, 0.0, -2.35)
    scene.collection.objects.link(obj)
    return obj


def save_editable_blend(out_dir, filename='short.blend'):
    path = out_dir / filename
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    return path


def add_organic_camera_drift(cam, start_f, end_f, amp=0.018, step=6):
    """Incommensurate sine micro-drift on delta_location (preserves all cam.location keyframes!)."""
    for f in range(start_f, end_f + 1, step):
        t = (f - start_f) / 30.0
        dx = amp * (math.sin(1.4 * t) + 0.5 * math.sin(2.42 * t) + 0.22 * math.sin(4.07 * t)) / 1.4
        dz = amp * 0.6 * (math.cos(1.1 * t) + 0.5 * math.cos(1.91 * t)) / 1.4
        cam.delta_location = (dx, 0.0, dz)
        cam.keyframe_insert('delta_location', frame=f)


def word_frame(timings, keyword, default_frame=None, stage=None, occurrence=1):
    from speech_spans import match_frame
    return match_frame(timings,keyword,default_frame,stage,occurrence)


def product_camera(scene, eye, aim, width):
    """Frame a known horizontal span on the target plane in portrait format."""
    camera=scene.camera
    camera.location=eye
    direction=Vector(aim)-Vector(eye)
    camera.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    camera.data.sensor_fit='HORIZONTAL'
    camera.data.lens=direction.length*camera.data.sensor_width/width


def apply_toon_npr(mat, lit_hex='#E6A832', shadow_hex='#6E4812', threshold=0.35):
    """Convert a material into a crisp 2-tone cel-shaded NPR shader for EEVEE Next."""
    if not mat:
        return mat
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    diff = nt.nodes.new('ShaderNodeBsdfDiffuse')
    s2rgb = nt.nodes.new('ShaderNodeShaderToRGB')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = hex_rgba(shadow_hex)
    ramp.color_ramp.elements[1].position = float(threshold)
    ramp.color_ramp.elements[1].color = hex_rgba(lit_hex)
    nt.links.new(diff.outputs['BSDF'], s2rgb.inputs['Shader'])
    nt.links.new(s2rgb.outputs['Color'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], out.inputs['Surface'])
    return mat


def add_line_art_outline(scene, collection=None, thickness=4, color=(0.04, 0.04, 0.04, 1.0)):
    """Add a Blender 5.x Grease Pencil Line Art outline object for comic/cel-shaded episodes."""
    gp_data = bpy.data.grease_pencils.new('LineArtOutline')
    gp_obj = bpy.data.objects.new('LineArtOutline', gp_data)
    scene.collection.objects.link(gp_obj)
    layer = gp_data.layers.new('Lines', set_active=True)
    layer.frames.new(1)
    gmat = bpy.data.materials.new('LineArtInk')
    bpy.data.materials.create_gpencil_data(gmat)
    gmat.grease_pencil.color = color
    gp_data.materials.append(gmat)
    mod = gp_obj.modifiers.new('LineArt', type='LINEART')
    mod.source_type = 'COLLECTION' if collection is not None else 'SCENE'
    if collection is not None:
        mod.source_collection = collection
    mod.target_layer = layer.name
    mod.target_material = gmat
    mod.thickness = int(thickness)
    return gp_obj
