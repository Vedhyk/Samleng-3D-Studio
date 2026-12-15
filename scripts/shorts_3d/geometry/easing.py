"""Deterministic easing equations & weight-driven reveal curves.

Adapted from Godot Engine's `scene/animation/easing_equations.h` (Robert Penner
curves + spring/back/bounce) and Pascal Editor's `construction-animation.md`
drop-weight rules (`DROP_FALL`, lead lift, overshoot settle).
"""
import math


def clamp01(t):
    """Clamp normalized time t into [0.0, 1.0]."""
    return 0.0 if t <= 0.0 else (1.0 if t >= 1.0 else float(t))


def _apply_mode(fn_in, t, mode):
    if mode == 'in':
        return fn_in(t)
    if mode == 'out':
        return 1.0 - fn_in(1.0 - t)
    if mode == 'in_out':
        return 0.5 * fn_in(t * 2.0) if t < 0.5 else 1.0 - 0.5 * fn_in((1.0 - t) * 2.0)
    raise ValueError(f'Unknown easing mode: {mode}')


def _bounce_out(t):
    if t < 1.0 / 2.75:
        return 7.5625 * t * t
    if t < 2.0 / 2.75:
        t -= 1.5 / 2.75
        return 7.5625 * t * t + 0.75
    if t < 2.5 / 2.75:
        t -= 2.25 / 2.75
        return 7.5625 * t * t + 0.9375
    t -= 2.625 / 2.75
    return 7.5625 * t * t + 0.984375


def ease(t, trans='cubic', mode='out', overshoot=1.70158, damping=0.65, freq=2.2):
    """Evaluate normalized easing curve in [0, 1] (can overshoot for back/spring/elastic)."""
    u = clamp01(t)
    if u == 0.0:
        return 0.0
    if u == 1.0:
        return 1.0

    key = str(trans).lower()
    if key == 'linear':
        return u
    if key == 'sine':
        return _apply_mode(lambda x: 1.0 - math.cos(x * math.pi * 0.5), u, mode)
    if key == 'quad':
        return _apply_mode(lambda x: x * x, u, mode)
    if key == 'cubic':
        return _apply_mode(lambda x: x * x * x, u, mode)
    if key == 'quart':
        return _apply_mode(lambda x: x ** 4, u, mode)
    if key == 'quint':
        return _apply_mode(lambda x: x ** 5, u, mode)
    if key == 'expo':
        return _apply_mode(lambda x: 0.0 if x == 0.0 else 2.0 ** (10.0 * (x - 1.0)), u, mode)
    if key == 'circ':
        return _apply_mode(lambda x: 1.0 - math.sqrt(max(0.0, 1.0 - x * x)), u, mode)
    if key == 'back':
        s = float(overshoot)
        return _apply_mode(lambda x: x * x * ((s + 1.0) * x - s), u, mode)
    if key == 'bounce':
        if mode == 'out':
            return _bounce_out(u)
        if mode == 'in':
            return 1.0 - _bounce_out(1.0 - u)
        return 0.5 * (1.0 - _bounce_out(1.0 - u * 2.0)) if u < 0.5 else 0.5 * _bounce_out(u * 2.0 - 1.0) + 0.5
    if key == 'elastic':
        p = 0.3
        s = p / 4.0
        return _apply_mode(
            lambda x: -(2.0 ** (10.0 * (x - 1.0))) * math.sin((x - 1.0 - s) * (2.0 * math.pi) / p),
            u,
            mode,
        )
    if key == 'spring':
        # Damped harmonic settle: starts at 0, settles cleanly at 1.
        decay = math.exp(-max(0.1, float(damping)) * 6.0 * u)
        osc = math.cos(float(freq) * 2.0 * math.pi * u)
        raw = 1.0 - decay * osc
        end_corr = 1.0 - math.exp(-max(0.1, float(damping)) * 6.0) * math.cos(float(freq) * 2.0 * math.pi)
        return raw / end_corr if abs(end_corr) > 1e-6 else raw
    raise ValueError(f'Unknown transition type: {trans}')


def reveal_drop_z(t, z_start, z_land, lead=0.0, drop_split=0.78):
    """Compute Z position for a construction drop with optional lead lift and settle.

    Before `drop_split`, accelerates downward under gravity (`quad` in).
    After `drop_split`, follows through slightly past `z_land` and settles back to rest.
    """
    u = clamp01(t)
    if u == 1.0:
        return float(z_land)
    z0 = float(z_start)
    z1 = float(z_land)
    if lead > 0.0 and u < 0.12:
        lift_u = ease(u / 0.12, 'sine', 'out')
        return z0 + float(lead) * lift_u
    eff_start = z0 + float(lead) if lead > 0.0 else z0
    t_fall_start = 0.12 if lead > 0.0 else 0.0
    if u <= drop_split:
        fall_u = (u - t_fall_start) / max(1e-6, drop_split - t_fall_start)
        return eff_start + (z1 - eff_start) * ease(fall_u, 'quad', 'in')
    settle_u = (u - drop_split) / max(1e-6, 1.0 - drop_split)
    overshoot = (z1 - eff_start) * 0.025
    return z1 + overshoot * math.sin(settle_u * math.pi) * (1.0 - settle_u)
