"""Camera choreography and per-frame state evaluation for the Jewel Rain Vortex explainer."""
import math
from mathutils import Vector


def _lerp(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, t))


def _smooth(a, b, f, f0, f1):
    if f1 <= f0:
        return b
    t = max(0.0, min(1.0, (f - f0) / (f1 - f0)))
    s = t * t * (3.0 - 2.0 * t)
    return _lerp(a, b, s)


def _vec_smooth(v0, v1, f, f0, f1):
    return Vector((
        _smooth(v0[0], v1[0], f, f0, f1),
        _smooth(v0[1], v1[1], f, f0, f1),
        _smooth(v0[2], v1[2], f, f0, f1),
    ))


def _aim_camera(cam, eye, target, lens=30.0):
    cam.location = eye
    cam.data.lens = lens
    direction = Vector(target) - Vector(eye)
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()


def _set_vis(objs, visible):
    for o in objs:
        o.hide_render = not visible
        o.hide_viewport = not visible


def pose(scene, rig, f, events):
    cam = rig['lights']['cam']
    dome = rig['dome']
    terraces = rig['terraces']
    hyd = rig['hyd']
    fx = rig['fx']
    train = rig['skytrain']['train']

    # Cutaway active from F271 through F1710 (Shots 3..9); full dome on Shots 1, 2, 10
    is_cutaway = 271 <= f <= 1710
    _set_vis(dome['full'], not is_cutaway)
    _set_vis(dome['half'], is_cutaway)
    _set_vis(terraces['full'], not is_cutaway)
    _set_vis(terraces['half'], is_cutaway)

    # Hypothetical flood rig visible only during Shot 3 (F271..F450)
    is_flood = 271 <= f <= 450
    _set_vis([fx['flood_grp'], fx['flood_puddle']], is_flood)
    fx['flood_grp'].hide_render = not is_flood
    for child in fx['flood_grp'].children:
        child.hide_render = not is_flood
        child.hide_viewport = not is_flood

    # Hide real acrylic funnel & basement tank during the hypothetical flat-floor flood test
    _set_vis([hyd['funnel'], hyd['funnel_lip'], hyd['tank_body']], not is_flood)

    # Waterfall rings continuous Z-drop
    for idx, ring in enumerate(hyd['wf_rings']):
        phase = ((idx / len(hyd['wf_rings'])) - (f * 0.022)) % 1.0
        z = -4.2 + phase * 29.2
        t = (z + 4.2) / 29.2
        ring.location = (0.0, 0.0, z)
        r_scale = 0.82 + 0.34 * t
        ring.scale = (r_scale, r_scale, 1.0)

    # Flood puddle expansion in Shot 3 (F271..F450)
    if is_flood:
        flood_t = max(0.08, min(1.0, (f - 280) / 130.0))
        fx['flood_puddle'].scale = (0.35 + 0.82 * flood_t, 0.35 + 0.82 * flood_t, 0.6 + 1.2 * flood_t)
        fx['flood_puddle'].location = (0.0, 0.0, 0.08 + 0.14 * flood_t)

    # Rain streaks visible in Shot 2 (F121..F270) and Shot 9 (F1501..F1710)
    is_rain = (121 <= f <= 270) or (1501 <= f <= 1710)
    for drop, rx, ry, k in fx['rain_drops']:
        drop.hide_render = not is_rain
        drop.hide_viewport = not is_rain
        if is_rain:
            z_fall = 38.0 - ((f * 1.15 + k * 2.3) % 16.0)
            drop.location = (rx, ry, z_fall)

    # Riser pulses climb in Shot 7 (F1051..F1290) and Shot 9 (F1501..F1710)
    show_riser = (1051 <= f <= 1290) or (1501 <= f <= 1710)
    for pulse, p_idx in hyd['riser_pulses']:
        pulse.hide_render = not show_riser
        pulse.hide_viewport = not show_riser
        if show_riser:
            pz = -8.5 + (((f * 0.35) + p_idx * 8.5) % 33.5)
            pulse.location = (pulse.location.x, 2.5, pz)

    # Evaporative cooling airflow puffs in Shot 8 (F1291..F1500)
    show_air = 1291 <= f <= 1500
    for puff, side, idx in fx['air_puffs']:
        puff.hide_render = not show_air
        puff.hide_viewport = not show_air
        if show_air:
            t = ((f - 1291) * 0.014 + idx * 0.20) % 1.0
            if t < 0.55:
                u = t / 0.55
                px = side * _lerp(12.0, 4.6, u)
                pz = _lerp(24.0, 3.5, u)
            else:
                u = (t - 0.55) / 0.45
                px = side * _lerp(4.6, 26.0, u)
                pz = _lerp(3.5, 6.2, u)
            puff.location = (px, -1.5, pz)
            s = 0.7 + 0.5 * math.sin(t * math.pi)
            puff.scale = (s, s, s)

    # Skytrain motion: Shot 1 (F1..F120) and Shot 9 (F1501..F1710)
    if f <= 120:
        tx = _lerp(-2.0, 22.0, (f - 1) / 119.0)
        train.location = (tx, 11.5, 13.95)
    elif 1501 <= f <= 1710:
        tx = _lerp(-30.0, 24.0, (f - 1501) / 209.0)
        train.location = (tx, 11.5, 13.95)
    else:
        train.location = (-60.0, 11.5, 13.95)

    # Lighting mood: slightly stormy in Shot 2, warm golden-hour in Shot 10
    sun = rig['lights']['sun']
    bg = rig['lights']['bg']
    if 121 <= f <= 270:
        sun.data.energy = 1.4
        bg.inputs['Strength'].default_value = 0.48
    elif f >= 1711:
        sun.data.energy = 2.6
        sun.data.color = (1.0, 0.82, 0.62)
        bg.inputs['Strength'].default_value = 0.65
    else:
        sun.data.energy = 3.2
        sun.data.color = (1.0, 0.96, 0.90)
        bg.inputs['Strength'].default_value = 0.85

    # Camera choreography (10 shots)
    if f <= 120:
        # Shot 1: Unobstructed interior atrium view showing waterfall + Skytrain passing
        eye = _vec_smooth((-8.0, -24.0, 18.0), (-3.0, -22.0, 16.5), f, 1, 120)
        tgt = _vec_smooth((0.0, 6.0, 15.0), (2.0, 6.0, 14.5), f, 1, 120)
        _aim_camera(cam, eye, tgt, lens=26.0)
    elif f <= 270:
        # Shot 2: Above the toroidal glass dome in monsoon rain
        eye = _vec_smooth((22.0, -64.0, 46.0), (14.0, -56.0, 40.0), f, 121, 270)
        tgt = (0.0, 0.0, 20.0)
        _aim_camera(cam, eye, tgt, lens=28.0)
    elif f <= 450:
        # Shot 3: Hypothetical flat-floor flood test
        eye = _vec_smooth((0.0, -30.0, 13.5), (6.0, -28.0, 11.5), f, 271, 450)
        tgt = (0.0, 0.0, 2.0)
        _aim_camera(cam, eye, tgt, lens=30.0)
    elif f <= 630:
        # Shot 4: Full vertical cutaway reveal (roof -> oculus -> garden -> basement)
        eye = _vec_smooth((0.0, -66.0, 11.0), (0.0, -58.0, 9.5), f, 451, 630)
        tgt = (0.0, 0.0, 9.0)
        _aim_camera(cam, eye, tgt, lens=29.0)
    elif f <= 840:
        # Shot 5: Close-up on the oculus rim & aerated nozzles, tilting down
        eye = _vec_smooth((6.0, -24.0, 29.0), (4.0, -26.0, 20.0), f, 631, 840)
        tgt = _vec_smooth((0.0, 0.0, 25.0), (0.0, 0.0, 14.0), f, 631, 840)
        _aim_camera(cam, eye, tgt, lens=34.0)
    elif f <= 1050:
        # Shot 6: Acrylic funnel & dry concourse with travelers
        eye = _vec_smooth((-8.0, -32.0, 4.5), (4.0, -30.0, 3.5), f, 841, 1050)
        tgt = (0.0, 0.0, 0.5)
        _aim_camera(cam, eye, tgt, lens=32.0)
    elif 1290 >= f > 1050:
        # Shot 7: Basement retention tank & twin pumps + risers (pulled back so pumps & risers stay in frame)
        eye = _vec_smooth((0.0, -48.0, -4.0), (0.0, -54.0, 2.0), f, 1051, 1290)
        tgt = _vec_smooth((0.0, 0.0, -5.0), (0.0, 0.0, 4.5), f, 1051, 1290)
        _aim_camera(cam, eye, tgt, lens=29.0)
    elif f <= 1500:
        # Shot 8: Wide cutaway showing evaporative downdraft cooling
        eye = _vec_smooth((0.0, -62.0, 12.0), (-6.0, -60.0, 11.0), f, 1291, 1500)
        tgt = (0.0, 0.0, 10.0)
        _aim_camera(cam, eye, tgt, lens=30.0)
    elif f <= 1710:
        # Shot 9: Locked vertical cutaway proof (rain + vortex + funnel + tank + Skytrain)
        _aim_camera(cam, (0.0, -64.0, 10.5), (0.0, 0.0, 9.0), lens=28.5)
    else:
        # Shot 10: Glowing dusk hero pull-back
        eye = _vec_smooth((16.0, -78.0, 32.0), (24.0, -90.0, 38.0), f, 1711, 1860)
        tgt = (0.0, 0.0, 14.0)
        _aim_camera(cam, eye, tgt, lens=28.0)
