"""Procedural monsoon rain, waterfall roar, basement pump hum, and Skytrain pass-by audio."""
import numpy as np
import build_sound as bs


def jewel_air(fx, events, rng):
    n = len(fx)
    sample = np.arange(n, dtype=np.float32)

    def filtered(size):
        a = rng.standard_normal(n).astype(np.float32)
        total = np.cumsum(a, dtype=np.float64)
        total[size:] -= total[:-size]
        return total.astype(np.float32) / np.sqrt(size)

    # Continuous aerated waterfall wash, ducked during basement/quiet beats
    wash = filtered(54) - 0.35 * filtered(260)
    wf_env = np.interp(
        sample,
        [
            0,
            events['storm_hit'] * 1600,
            events['oculus_close'] * 1600,
            events['pump_start'] * 1600,
            events['cool_flow'] * 1600,
            events['proof_align'] * 1600,
            n - 1,
        ],
        [0.85, 0.72, 1.0, 0.42, 0.68, 0.92, 0.75],
    )
    fx += bs.level(wash, -37) * wf_env

    # Monsoon rain patter during storm_hit (F121..F270) and proof (F1501..F1710)
    rain = bs.level(filtered(12), -34)
    for a_f, b_f in ((121, 270), (1501, 1690)):
        a, b = (a_f - 1) * 1600, b_f * 1600
        env = np.hanning(b - a)
        fx[a:b] += rain[a:b] * env

    # Low basement pump hum (F1051..F1290)
    t = sample / 48000.0
    hum = np.sin(2 * np.pi * 92.0 * t) * 0.6 + np.sin(2 * np.pi * 184.0 * t) * 0.25
    a_p, b_p = (1051 - 1) * 1600, 1290 * 1600
    fx[a_p:b_p] += bs.level(hum[a_p:b_p], -36) * np.hanning(b_p - a_p)

    # Skytrain pass-by whoosh at train_pass (F28) and proof_align (F1560)
    whoosh = bs.level(filtered(28) + 0.45 * filtered(140), -33)
    for ev_name, half_s in (('train_pass', 0.95), ('proof_align', 1.1)):
        center = (events[ev_name] - 1) * 1600
        width = int(half_s * 48000)
        a, b = max(0, center - width), min(n, center + width)
        dist = (sample[a:b] - center) / width
        fx[a:b] += whoosh[a:b] * (0.5 + 0.5 * np.cos(np.pi * dist)) ** 1.5

    fx[:4800] *= np.linspace(0, 1, 4800)
    fx[-24000:] *= np.linspace(1, 0, 24000)
    return fx
