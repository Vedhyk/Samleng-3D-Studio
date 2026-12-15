"""Deterministic frame-by-frame pose, physics invariants, and camera choreography."""
import math
from lookdev import product_camera
from motion_easing import lerp_ease, overshoot, smooth as _smooth, snap_out
from slot_reels import reel_angle_for_stop

LOSS_STOPS = (0, 0, 1)   # Bell, Bell, Lemon
WIN_STOPS = (0, 0, 0)    # Bell, Bell, Bell


def _lerp(a, b, f, f0, f1):
    return lerp_ease(a, b, f, f0, f1, _smooth)


def pose(scene, rig, f, e):
    """Evaluate all mechanical parts and camera at frame `f` without statefulness."""
    cab = rig['cabinet']
    reels = rig['reels']['reels']
    mech = rig['mech']

    # Cutaway shroud: visible in exterior hook (1..90), win spin start (1081..1140), payoff (1681..1800)
    show_shroud = (f <= 90) or (1081 <= f <= 1140) or (f >= 1681)
    cab['shroud'].location.x = 0.0 if show_shroud else 18.0

    # Handle pull & return: cycle 1 (95..290), cycle 2 (1090..1170)
    if f < 95:
        h_ang = 0.0
    elif f < 290:
        h_ang = _lerp(0.0, 1.15, f, 105, 200) if f < 210 else _lerp(1.15, 0.0, f, 210, 285)
    elif f < 1090:
        h_ang = 0.0
    elif f < 1170:
        h_ang = _lerp(0.0, 1.05, f, 1092, 1130) if f < 1132 else _lerp(1.05, 0.0, f, 1132, 1168)
    else:
        h_ang = 0.0
    cab['handle'].rotation_euler.x = h_ang
    cab['fork'].rotation_euler.x = h_ang * 0.72
    cab['main_spring'].scale.z = 1.0 + 0.35 * (h_ang / 1.15)

    # Kicker snap at F315
    if 305 <= f <= 355:
        k_ang = lerp_ease(0.0, 0.65, f, 308, 315, snap_out) if f < 318 else _lerp(0.65, 0.0, f, 318, 350)
    else:
        k_ang = 0.0
    mech['kicker'].rotation_euler.x = k_ang

    # Fan governor spins during clockwork phase (320..730) and quick second spin (1135..1225)
    if 320 <= f <= 730:
        mech['gov'].rotation_euler.y = (f - 320) * 0.42
    elif 1135 <= f <= 1225:
        mech['gov'].rotation_euler.y = (f - 1135) * 0.55
    else:
        mech['gov'].rotation_euler.y = 0.0

    # Reel angles + staggered stop pawls
    _pose_reels_and_pawls(reels, mech['pawls'], f, e)

    # Feeler travel: retracted during spin; probes at F910 (blocked by Lemon) and F1280 (passes Bell)
    if f < 880:
        fy = 0.24
    elif f < 1080:
        # Losing spin: blocked at y = 0.075 (disc face at y=-0.01, pin length=0.14 -> hits at feeler_y=0.115?
        # Let's check: pin tip is at feeler_y - 0.14. Disc back face is at SHAFT_Y + 0.008? No, disc is in XZ plane at y = -0.14 +/- 0.008!
        # Wait: disc sits at y = SHAFT_Y = -0.14, extending radially to y = -0.14 + 0.185 = +0.045!
        # Wait: disc thickness is along X (x_center = 0.115, thickness = 0.016), so disc back edge is at y = +0.045, and solid face spans y = -0.14..+0.045.
        # At feeler_y = 0.14, pin tip is at 0.00 (inside disc radial span!). Wait: disc is at X = DISC_X, thickness 0.016, so pin at X = DISC_X enters the hole in Y?
        # Wait: if the disc is in the YZ plane (normal = X), a pin moving in -Y enters from +Y toward -Y into a radial slot/notch cut into the outer rim of the disc!
        # Yes! At local angle pi (+Y), the notch removes material from r_in=0.055 to r_out=0.185 -> y from -0.085 to +0.045!
        # So solid disc outer edge at +Y is y = SHAFT_Y + 0.185 = +0.045.
        # When retracted: feeler_y = 0.24 -> pin tip at 0.10 (clear of +0.045).
        # When blocked on solid steel (Lemon): pin tip stops at y = +0.045 -> feeler_y = 0.185!
        # When passing through aligned Bell hole: pin tip enters to y = -0.045 -> feeler_y = 0.095!
        fy = _lerp(0.24, 0.185, f, 885, e['feeler_block'])
    elif f < 1235:
        fy = _lerp(0.185, 0.24, f, 1082, 1110)
    else:
        fy = _lerp(0.24, 0.095, f, 1245, e['feeler_pass'])
    mech['feeler'].location.y = fy

    # Physical invariant: feeler cannot pass deeper than 0.185 when Reel 2 is Lemon
    if f < 1100 and fy < 0.184:
        raise ValueError('Feeler penetrated solid Lemon disc!')

    # Payout lever pivots only when feeler passes beyond travel reference (f >= lever_trip)
    if f < e['lever_trip']:
        mech['lever'].rotation_euler.z = 0.0
    else:
        mech['lever'].rotation_euler.z = lerp_ease(0.0, 0.34, f, e['lever_trip'], e['slide_release'], snap_out)

    # Brass coin slide withdraws only after lever trips (stays inside closed cabinet)
    if f < e['slide_release']:
        slide_y = -0.16
    else:
        slide_y = _lerp(-0.16, -0.25, f, e['slide_release'], 1555)
    mech['slide'].location.y = slide_y

    # Metered coins drop down chute into front tray
    _pose_coins(mech['coins'], f, e)

    # Camera choreography
    _pose_camera(scene, f)


def _pose_reels_and_pawls(reels, pawls, f, e):
    stops_hook = (0, 0, 1)
    for i, (reel, pawl) in enumerate(zip(reels, pawls)):
        if f <= 90:
            # Hook: Reel 0,1 at Bell; Reel 2 clicks onto Lemon at F22
            if i < 2:
                ang = reel_angle_for_stop(stops_hook[i])
            else:
                ang = _lerp(reel_angle_for_stop(0) - 0.9, reel_angle_for_stop(1), f, 1, e['hook_stop'])
            p_ang = 0.0
        elif f < e['kicker_snap']:
            ang = reel_angle_for_stop(stops_hook[i])
            p_ang = _lerp(0.0, 0.28, f, 130, 180)
        elif f < 730:
            stop_ev = (e['stop_1'], e['stop_2'], e['stop_3'])[i]
            target_ang = reel_angle_for_stop(LOSS_STOPS[i]) + math.tau * (3 + i)
            if f < stop_ev:
                t = (f - e['kicker_snap']) / (stop_ev - e['kicker_snap'])
                ang = reel_angle_for_stop(stops_hook[i]) + (target_ang - reel_angle_for_stop(stops_hook[i])) * _smooth(t)
                p_ang = 0.28 if f < stop_ev - 18 else _lerp(0.28, 0.0, f, stop_ev - 18, stop_ev)
            else:
                ang = target_ang
                p_ang = 0.0
        elif f < 1130:
            ang = reel_angle_for_stop(LOSS_STOPS[i])
            p_ang = 0.0 if f < 1100 else _lerp(0.0, 0.28, f, 1100, 1125)
        elif f < e['win_align']:
            target_ang = reel_angle_for_stop(WIN_STOPS[i]) + math.tau * 2
            t = (f - 1130) / (e['win_align'] - 1130)
            ang = reel_angle_for_stop(LOSS_STOPS[i]) + (target_ang - reel_angle_for_stop(LOSS_STOPS[i])) * _smooth(t)
            p_ang = 0.28 if f < e['win_align'] - 15 else _lerp(0.28, 0.0, f, e['win_align'] - 15, e['win_align'])
        else:
            ang = reel_angle_for_stop(WIN_STOPS[i])
            p_ang = 0.0
        reel.rotation_euler.x = ang
        pawl.rotation_euler.x = p_ang


def _pose_coins(coins, f, e):
    for i, c in enumerate(coins):
        drop_start = 1515 + i * 32
        land_f = e['coin_tray_1'] + i * 20
        if f < drop_start:
            c.location = (-0.18, -0.16, 0.26 + i * 0.016)
        elif f < land_f:
            t = overshoot((f - drop_start) / max(1, land_f - drop_start), 1.2)
            tx = -0.24 + i * 0.12
            c.location = (_lerp(-0.18, tx, f, drop_start, land_f),
                          _lerp(-0.16, -0.59, f, drop_start, land_f),
                          0.26 - 0.155 * t + 0.04 * math.sin(min(1.0, max(0.0, t)) * math.pi))
        else:
            tx = -0.24 + i * 0.12
            c.location = (tx, -0.59, 0.105)


def _pose_camera(scene, f):
    if f <= 90:
        # Frontal payline + empty coin tray
        t = _smooth((f - 1) / 89.0)
        pos = (0.0, -2.10, 0.56 - 0.10 * t)
        tgt = (0.0, -0.45, 0.48 - 0.12 * t)
        width = 1.65
    elif f <= 300:
        if f <= 208:
            # Arc to right-side sectional opening for handle pull (steady during motion_probe window 130..200)
            pos = (_lerp(0.45, 1.85, f, 91, 130), _lerp(-1.75, -0.65, f, 91, 130), 0.68)
            tgt = (0.25, -0.08, 0.54)
            width = 1.60
        else:
            # Mid-shot snap cut to main spring & feeler retraction
            pos = (1.35, -0.78, 0.50)
            tgt = (0.18, -0.04, 0.44)
            width = 0.95
    elif f <= 480:
        # Low macro alongside kicker
        pos = (0.28, -1.25, 0.28)
        tgt = (0.05, 0.0, 0.42)
        width = 0.85
    elif f <= 750:
        if f <= 580:
            # Track fan governor into first pawl drop (F540)
            pos = (_lerp(0.65, 0.35, f, 481, 580), -1.35, 0.88)
            tgt = (_lerp(0.18, 0.04, f, 481, 580), 0.05, 0.72)
            width = 1.12
        elif f <= 660:
            # Snap cut closer on middle pawl drop (F620)
            pos = (0.18, -1.18, 0.84)
            tgt = (0.0, 0.04, 0.70)
            width = 0.86
        else:
            # Snap cut to third pawl drop (F700)
            pos = (-0.06, -1.15, 0.82)
            tgt = (-0.12, 0.04, 0.70)
            width = 0.82
    elif f <= 870:
        # Orbit into profile to reveal perforated payout discs
        pos = (_lerp(0.85, 1.25, f, 751, 865), _lerp(-1.10, -0.12, f, 751, 865), 0.66)
        tgt = (0.14, -0.04, 0.58)
        width = 1.25
    elif f <= 1080 or (1231 <= f <= 1470):
        # Locked macro proof composition (identical for Loss & Win!)
        pos = (1.12, -0.62, 0.42)
        tgt = (0.12, 0.05, 0.42)
        width = 0.68
    elif f <= 1230:
        # Reset & winning spin
        pos = (0.45, -1.75, 0.66)
        tgt = (0.0, -0.18, 0.56)
        width = 1.55
    elif f <= 1680:
        # Descend to sectional macro of brass coin slide stack
        pos = (-0.42, -1.05, 0.38)
        tgt = (-0.18, -0.22, 0.24)
        width = 0.75
    elif f <= 1800:
        # Pull back to opening frontal composition: coins in tray under 3 Bells
        pos = (_lerp(-0.25, 0.0, f, 1681, 1740), -2.10, 0.64)
        tgt = (0.0, -0.48, 0.36)
        width = 1.65
    else:
        # Animated outro: slow hero orbit and slight pull-back over settled coins and 3 Bells
        pos = (_lerp(0.0, 0.38, f, 1801, 1910), _lerp(-2.10, -2.35, f, 1801, 1910), _lerp(0.64, 0.74, f, 1801, 1910))
        tgt = (0.0, -0.48, 0.36)
        width = _lerp(1.65, 1.82, f, 1801, 1910)
    if f > 30:
        dx = 0.012 * math.sin(f * 0.085)
        dz = 0.008 * math.cos(f * 0.065)
        pos = (pos[0] + dx, pos[1], pos[2] + dz)
    product_camera(scene, pos, tgt, width)
