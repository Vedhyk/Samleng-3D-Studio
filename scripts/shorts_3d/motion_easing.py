"""Asymmetric mechanical easing curves for snappy 3D animation pacing."""
import math


def clamp01(t):
    """Clamp normalized time t to [0.0, 1.0]."""
    return max(0.0, min(1.0, float(t)))


def smooth(t):
    """Symmetric Hermite ease for camera moves."""
    u = clamp01(t)
    return u * u * (3.0 - 2.0 * u)


def snap_out(t):
    """Fast-attack cubic ease-out for crisp mechanical snaps, pawls, and levers."""
    u = 1.0 - clamp01(t)
    return 1.0 - u * u * u


def snap_in(t):
    """Accelerating cubic ease-in for drops and spring releases."""
    u = clamp01(t)
    return u * u * u


def overshoot(t, strength=1.5):
    """Cubic ease-out with subtle mechanical rebound for coin drops and latches."""
    u = clamp01(t) - 1.0
    return 1.0 + u * u * ((strength + 1.0) * u + strength)


def lerp_ease(a, b, f, f0, f1, ease=smooth):
    """Interpolate from a to b over frames [f0, f1] using the chosen easing curve."""
    if f <= f0:
        return a
    if f >= f1:
        return b
    return a + (b - a) * ease((f - f0) / (f1 - f0))
