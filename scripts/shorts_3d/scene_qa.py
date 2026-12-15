"""Pre-render Blender 5.x Scene QA Gate (adapted from MIT blender-shorts-agent & hybrid-3d-explainer-shorts).
Catches framing clips, velocity pops, frozen shots, un-applied Booleans, .001 duplicates, and EEVEE alpha traps."""
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from review.spatial_checks import check_buried_objects, check_geometry_budget

W, H = 1080, 1920


def _set_const_vis(obj, frame, hide):
    obj.hide_render = hide
    obj.hide_viewport = hide
    obj.keyframe_insert('hide_render', frame=frame)
    obj.keyframe_insert('hide_viewport', frame=frame)
    ad = obj.animation_data
    if ad and ad.action:
        for layer in getattr(ad.action, 'layers', []):
            for strip in getattr(layer, 'strips', []):
                for bag in getattr(strip, 'channelbags', []):
                    for fc in bag.fcurves:
                        if fc.data_path in ('hide_render', 'hide_viewport'):
                            for kp in fc.keyframe_points:
                                kp.interpolation = 'CONSTANT'


def key_vis_recursive(obj, frame, hide):
    """Blender 5.x safe CONSTANT visibility keyframe across parent & children_recursive."""
    _set_const_vis(obj, frame, hide)
    for child in obj.children_recursive:
        _set_const_vis(child, frame, hide)


def screen_box_px(scene, cam, obj, depsgraph):
    """Return [x0, y0, x1, y1] in 1080x1920 pixels (top-left origin), or None if behind camera."""
    ev = obj.evaluated_get(depsgraph)
    pts = [world_to_camera_view(scene, cam, ev.matrix_world @ Vector(c)) for c in ev.bound_box]
    front = [p for p in pts if p.z > 0]
    if not front:
        return None
    xs = [p.x * W for p in front]
    ys = [(1.0 - p.y) * H for p in front]
    return [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)]


def run_scene_qa(scene, f0=1, f1=None, hero_names=None, sample_step=15):
    """Run automated geometry, material, framing, and motion checks on `scene`."""
    f1 = f1 or scene.frame_end
    orig = scene.frame_current
    warnings, errors = [], []

    # 1. Duplicate .001 names & live Boolean modifiers
    dups = sorted(o.name for o in scene.objects if len(o.name) > 4 and o.name[-4:-3] == '.' and o.name[-3:].isdigit())
    if dups:
        warnings.append(f'duplicate_names: {dups[:6]}')
    live_bools = sorted(o.name for o in scene.objects if not o.hide_render and any(m.type == 'BOOLEAN' for m in o.modifiers))
    if live_bools:
        warnings.append(f'live_booleans (apply before render): {live_bools[:6]}')

    # 2. EEVEE Next translucent material trap (Alpha < 0.99 without BLENDED)
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf and bsdf.inputs['Alpha'].default_value < 0.99:
            if getattr(mat, 'surface_render_method', 'DITHERED') != 'BLENDED':
                mat.surface_render_method = 'BLENDED'
                warnings.append(f'auto_fixed_eevee_blended: {mat.name}')

    # 3. Framing + velocity pops across sampled frames
    heroes = [scene.objects[n] for n in (hero_names or []) if n in scene.objects]
    track = heroes or [o for o in scene.objects if o.type == 'MESH' and not o.hide_render][:8]
    if scene.camera:
        track = track + [scene.camera]
    dg = bpy.context.evaluated_depsgraph_get()
    prev_pos, prev_step, moved_any, static_steps, total_steps = {}, 0.0, False, 0, 0
    try:
        for f in range(f0, f1 + 1, max(1, sample_step)):
            scene.frame_set(f)
            dg.update()
            cam = scene.camera
            for obj in heroes:
                if obj.hide_render:
                    continue
                box = screen_box_px(scene, cam, obj, dg) if cam else None
                if box is None:
                    errors.append(f'hero_behind_camera: {obj.name}@{f}')
                elif box[2] < 20 or box[0] > W - 20 or box[3] < 40 or box[1] > H - 40:
                    errors.append(f'hero_offscreen: {obj.name}@{f} box={box}')
            cur = {o.name: o.evaluated_get(dg).matrix_world.translation.copy() for o in track}
            if prev_pos:
                total_steps += 1
                max_d = max((cur[k] - prev_pos[k]).length for k in cur if k in prev_pos)
                if max_d > 1e-4:
                    moved_any = True
                else:
                    static_steps += 1
                if prev_step > 1e-3 and max_d > prev_step * 8.0 and max_d > 0.35:
                    warnings.append(f'velocity_pop@{f}: jump={max_d:.2f}m vs prev={prev_step:.2f}m')
                prev_step = max_d
            prev_pos = cur
    finally:
        scene.frame_set(orig)

    if not moved_any and f1 > f0:
        errors.append('frozen_scene: zero motion detected across sampled frames')
    elif total_steps > 0 and (static_steps / total_steps) > 0.15:
        warnings.append(f'high_static_ratio: {static_steps}/{total_steps} sampled intervals static (>15%)')

    # 4. Spatial buried-object & triangle-budget checks (Pascal author-scene-checks / compile pattern)
    bboxes, total_tris = [], 0
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        ev = obj.evaluated_get(dg)
        mesh = ev.to_mesh()
        try:
            total_tris += sum(max(1, len(p.vertices) - 2) for p in mesh.polygons)
        finally:
            ev.to_mesh_clear()
        zs = [(ev.matrix_world @ Vector(c)).z for c in ev.bound_box]
        lname = obj.name.lower()
        bboxes.append({
            'name': obj.name,
            'min_z': min(zs),
            'max_z': max(zs),
            'hide_render': obj.hide_render,
            'is_ground': any(k in lname for k in ('ground', 'floor', 'terrain', 'water', 'ocean', 'soil')),
        })
    for issue in check_buried_objects(bboxes) + check_geometry_budget(total_tris, len(bboxes)):
        warnings.append(f"{issue['category']}: {issue['defect']}")

    return {'ok': len(errors) == 0, 'errors': errors, 'warnings': warnings}


def require_visible(scene, obj, margin=.05):
    """Reject cropped centers, hidden or occluded action geometry in a rendered view."""
    deps=scene.view_layers[0].depsgraph
    cam=scene.camera
    box=screen_box_px(scene,cam,obj,deps)
    if (obj.hide_render or not box or box[0]<W*margin or box[2]>W*(1-margin)
            or box[1]<H*margin or box[3]>H*(1-margin)):
        raise ValueError(f'{obj.name} clipped or hidden at {scene.frame_current}: {box}')
    # Ray tests use viewport visibility. Skip hidden-for-render shell and text.
    eye=cam.matrix_world.translation.copy()
    end=obj.matrix_world.translation
    direction=(end-eye).normalized()
    for _ in range(32):
        ok,pos,_,_,hit,_=scene.ray_cast(deps,eye,direction,distance=(end-eye).length+.002)
        if not ok:
            break
        if hit.original==obj:
            return box
        if not hit.hide_render and hit.type!='FONT':
            raise ValueError(f'{obj.name} blocked by {hit.name} at {scene.frame_current}')
        eye=pos+direction*.0001
    raise ValueError(f'No visible surface on {obj.name}')


def check_latch(rig,released):
    gap=rig['disc'].location.z-.0375-rig['magnet'].location.z-.0425
    travel=rig['contact'].location.z-.19
    spring=.192-rig['spring'].scale.z
    expected=.104 if released else 0.
    if max(abs(v-expected) for v in (gap,travel,spring))>.0001:
        raise ValueError(f'Latch state mismatch: {gap}, {travel}, {spring}')
