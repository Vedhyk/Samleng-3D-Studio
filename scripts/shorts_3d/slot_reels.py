"""Three independent reels: symbol drums, blued-steel star wheels, and perforated payout discs."""
from math import cos, pi, sin, tau
from engine.mesh import Batch, group

STOPS = 10
STEP_ANGLE = tau / STOPS
# Index 0 = Bell, Index 1 = Lemon, others alternate Bell / Lemon / Bar
REEL_SYMBOLS = ['bell', 'lemon', 'bar', 'bell', 'lemon', 'bar', 'bell', 'lemon', 'bar', 'lemon']
REEL_X = (-0.31, 0.0, 0.31)
SHAFT_Y = -0.14
SHAFT_Z = 0.62


def reel_angle_for_stop(stop_idx):
    """Return X-rotation (radians) that places stop_idx directly at the front payline (-Y)."""
    return stop_idx * STEP_ANGLE


def build_reels(root):
    """Build common shaft and 3 independent reel assemblies (symbol drum + star wheel + payout disc)."""
    assy = group('ReelAssembly', root)
    sb = Batch()
    sb.rod((-0.58, SHAFT_Y, SHAFT_Z), (0.58, SHAFT_Y, SHAFT_Z), 0.026, 'satin_steel', 18)
    for sx in (-0.54, 0.54):
        sb.box((sx, SHAFT_Y + 0.04, SHAFT_Z + 0.14), (0.04, 0.12, 0.30), 'blued_steel')
    sb.make('CommonShaft', assy, bevel=0.003)

    reels = []
    for idx, rx in enumerate(REEL_X):
        piv = group(f'Reel_{idx}', assy, loc=(rx, SHAFT_Y, SHAFT_Z))
        rb = Batch()
        # Symbol drum (radius 0.21, width 0.18)
        _add_drum(rb, x0=-0.09, x1=0.09, r=0.205, key='cream')
        # 10 symbol badges around perimeter (Bell = gold_sym, Lemon = lemon_sym, Bar = crimson)
        for s_idx, sym in enumerate(REEL_SYMBOLS):
            ang = s_idx * STEP_ANGLE
            _add_symbol_badge(rb, ang, sym)

        # Blued-steel 10-tooth star wheel rigidly fixed to left side of each reel
        _add_star_wheel(rb, x_center=-0.12, thickness=0.018, r_root=0.125, r_tip=0.168)

        # Satin-steel perforated payout disc rigidly fixed to right side of each reel
        # At Bell stops (0, 3, 6), disc has an actual open notch/slot at feeler radius!
        _add_payout_disc(rb, x_center=0.115, thickness=0.016, r_in=0.055, r_out=0.185)

        rb.make(f'ReelMesh_{idx}', piv, bevel=0.002)
        reels.append(piv)
    return dict(assy=assy, reels=reels)


def _add_drum(batch, x0, x1, r, key, segs=30):
    rows = [[(x, -r * cos(tau * i / segs), r * sin(tau * i / segs)) for i in range(segs)]
            for x in (x0, x1)]
    batch.rings(rows, key, cap=True)


def _add_symbol_badge(batch, ang, sym):
    """Place a distinct 3D symbol block at angle `ang` around X (0 = front -Y)."""
    yc = -0.212 * cos(ang)
    zc = 0.212 * sin(ang)
    # Normal vector points radially outward in YZ
    ny, nz = -cos(ang), sin(ang)
    ty, tz = -sin(ang), -cos(ang)
    if sym == 'bell':
        # Gold bell: wider base + narrower crown
        _oriented_box(batch, (0.0, yc, zc), (ny, nz), (ty, tz), (0.085, 0.018, 0.048), 'gold_sym')
        _oriented_box(batch, (0.0, yc + 0.018 * tz, zc - 0.018 * ty), (ny, nz), (ty, tz),
                      (0.052, 0.020, 0.036), 'gold_sym')
    elif sym == 'lemon':
        # Bright yellow lemon: rounded-looking diamond/oval block
        _oriented_box(batch, (0.0, yc, zc), (ny, nz), (ty, tz), (0.092, 0.018, 0.044), 'lemon_sym')
    else:
        # Crimson BAR plate
        _oriented_box(batch, (0.0, yc, zc), (ny, nz), (ty, tz), (0.11, 0.016, 0.032), 'crimson')


def _oriented_box(batch, center, n_yz, t_yz, dims, key):
    cx, cy, cz = center
    dx, dn, dt = dims[0] * 0.5, dims[1] * 0.5, dims[2] * 0.5
    ny, nz = n_yz
    ty, tz = t_yz
    pts = []
    for sx in (-1, 1):
        for sn, st in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            pts.append((cx + sx * dx,
                        cy + sn * dn * ny + st * dt * ty,
                        cz + sn * dn * nz + st * dt * tz))
    batch.poly(pts, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                     (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], key)


def _add_star_wheel(batch, x_center, thickness, r_root, r_tip):
    x0, x1 = x_center - thickness * 0.5, x_center + thickness * 0.5
    n_pts = STOPS * 4
    rows = []
    for x in (x0, x1):
        ring = []
        for i in range(n_pts):
            a = tau * i / n_pts
            phase = i % 4
            r = r_tip if phase in (1, 2) else r_root
            ring.append((x, -r * cos(a), r * sin(a)))
        rows.append(ring)
    batch.rings(rows, 'blued_steel', cap=True)


def _add_payout_disc(batch, x_center, thickness, r_in, r_out):
    """Build perforated payout disc with real physical cutouts at Bell angles."""
    x0, x1 = x_center - thickness * 0.5, x_center + thickness * 0.5
    # Outer ring split into solid arcs between Bell holes (Bell at indices 0, 3, 6)
    # Feeler probes at +Y (back of reel, angle = pi). When stop_idx is at -Y (0),
    # index s_idx rotates to +Y when reel_angle = -s_idx*STEP_ANGLE -> local angle = pi + s_idx*STEP_ANGLE.
    hole_angles = [(pi + s * STEP_ANGLE) % tau for s, sym in enumerate(REEL_SYMBOLS) if sym == 'bell']
    hole_half = 0.19
    segs_arc = 80
    solid_flags = []
    for i in range(segs_arc):
        a = tau * (i + 0.5) / segs_arc
        in_hole = any(abs((a - h + pi) % tau - pi) < hole_half for h in hole_angles)
        solid_flags.append(not in_hole)

    # Build solid arc segments on outer rim (r_in..r_out)
    i = 0
    while i < segs_arc:
        if not solid_flags[i]:
            i += 1
            continue
        start = i
        while i < segs_arc and solid_flags[i]:
            i += 1
        end = i
        arc_rows = []
        for k in range(start, end + 1):
            a = tau * k / segs_arc
            arc_rows.append([
                (x0, -r_in * cos(a), r_in * sin(a)),
                (x0, -r_out * cos(a), r_out * sin(a)),
                (x1, -r_out * cos(a), r_out * sin(a)),
                (x1, -r_in * cos(a), r_in * sin(a)),
            ])
        batch.rings(arc_rows, 'satin_steel', cap=True)
    # Add inner hub cylinder
    _add_drum(batch, x0, x1, r_in + 0.008, 'satin_steel', segs=24)
