"""Exterior jade-enamel cabinet, payline bezel, handle assembly, and front coin tray."""
from math import cos, sin, tau
from engine.mesh import Batch, group, solid


def build_cabinet(root):
    """Build cabinet, removable cutaway housing, front coin tray, and handle rig."""
    cab = group('Cabinet', root)
    # Permanent structural base & back frame (always visible)
    base = Batch()
    base.box((0.0, 0.0, 0.045), (1.36, 1.06, 0.09), 'jade')
    base.box((0.0, -0.50, 0.065), (1.28, 0.10, 0.05), 'nickel')
    # Left side wall (opaque jade) and back frame
    base.box((-0.64, 0.02, 0.62), (0.08, 1.02, 1.06), 'jade')
    base.box((0.0, 0.50, 0.62), (1.28, 0.08, 1.06), 'jade')
    # Top crown & coin entry slot
    base.box((0.0, 0.02, 1.17), (1.36, 1.06, 0.09), 'jade')
    base.box((0.42, -0.15, 1.225), (0.14, 0.20, 0.025), 'nickel')
    base.box((0.42, -0.15, 1.24), (0.025, 0.11, 0.01), 'bakelite')
    # Coin tray cup at lower front (visible in hook & payoff)
    base.box((0.0, -0.60, 0.055), (0.86, 0.22, 0.04), 'nickel')
    base.box((0.0, -0.70, 0.075), (0.86, 0.035, 0.04), 'nickel')
    for sx in (-0.42, 0.42):
        base.box((sx, -0.60, 0.075), (0.035, 0.22, 0.04), 'nickel')
    # Chute opening behind tray
    base.box((0.0, -0.50, 0.15), (0.36, 0.08, 0.10), 'bakelite')
    base.make('CabinetBase', cab, bevel=0.008)

    # Removable front & right-side cutaway shroud (slides away for interior shots)
    shroud = group('CutawayShroud', cab)
    sb = Batch()
    # Right side wall
    sb.box((0.64, 0.02, 0.62), (0.08, 1.02, 1.06), 'jade')
    # Front upper/lower panels around 3-reel window
    sb.box((0.0, -0.50, 0.96), (1.28, 0.08, 0.34), 'jade')
    sb.box((0.0, -0.50, 0.28), (1.28, 0.08, 0.26), 'jade')
    for sx in (-0.54, 0.54):
        sb.box((sx, -0.50, 0.62), (0.20, 0.08, 0.46), 'jade')
    # Polished nickel reel window bezel + vertical dividers
    sb.box((0.0, -0.535, 0.81), (0.98, 0.04, 0.045), 'nickel')
    sb.box((0.0, -0.535, 0.43), (0.98, 0.04, 0.045), 'nickel')
    for sx in (-0.47, -0.16, 0.16, 0.47):
        sb.box((sx, -0.535, 0.62), (0.032, 0.04, 0.38), 'nickel')
    # Red payline marker bars on left & right of window
    for sx in (-0.495, 0.495):
        sb.box((sx, -0.55, 0.62), (0.04, 0.025, 0.022), 'crimson')
    sb.make('ShroudMesh', shroud, bevel=0.006)

    # Handle assembly on right side (+X)
    handle_pivot = group('HandlePivot', cab, loc=(0.70, -0.05, 0.46))
    hb = Batch()
    hb.rod((-0.10, 0.0, 0.0), (0.08, 0.0, 0.0), 0.055, 'nickel', 18)
    hb.rod((0.05, 0.0, 0.0), (0.05, 0.0, 0.56), 0.026, 'nickel', 14)
    hb.make('HandleArm', handle_pivot, bevel=0.004)
    kb = Batch()
    _add_sphere(kb, (0.05, 0.0, 0.60), 0.072, 'bakelite')
    kb.make('HandleKnob', handle_pivot)

    # Internal operating fork & main drive spring (mounted inside right frame)
    fork_pivot = group('OperatingFork', cab, loc=(0.54, -0.05, 0.46))
    fb = Batch()
    fb.box((0.0, 0.14, 0.0), (0.04, 0.32, 0.055), 'blued_steel')
    fb.box((0.0, 0.28, -0.09), (0.04, 0.055, 0.20), 'blued_steel')
    fb.make('ForkArm', fork_pivot, bevel=0.003)

    spring = group('MainSpring', cab, loc=(0.54, 0.22, 0.22))
    _make_coil_mesh('MainSpringMesh', spring, radius=0.036, wire=0.007, turns=9, height=0.22, mat='spring_dark')

    return dict(cab=cab, shroud=shroud, handle=handle_pivot, fork=fork_pivot, main_spring=spring)


def _add_sphere(batch, center, r, key, segs=14, rings=10):
    cx, cy, cz = center
    rows = []
    for i in range(rings + 1):
        phi = 0.02 + (3.14159 - 0.04) * i / rings
        rows.append([(cx + r * sin(phi) * cos(tau * j / segs),
                      cy + r * sin(phi) * sin(tau * j / segs),
                      cz + r * cos(phi)) for j in range(segs)])
    batch.rings(rows, key, cap=True)


def _make_coil_mesh(name, parent, radius, wire, turns, height, mat, steps_per_turn=14):
    b = Batch()
    total = turns * steps_per_turn
    pts = []
    for i in range(total + 1):
        t = i / total
        a = tau * turns * t
        pts.append((radius * cos(a), radius * sin(a), t * height))
    for p0, p1 in zip(pts, pts[1:]):
        b.rod(p0, p1, wire, mat, 6)
    return b.make(name, parent)
