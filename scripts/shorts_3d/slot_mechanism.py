"""Internal mechanism: kicker, fan governor, stop pawls, feeler linkage, and coin slide."""
from math import cos, sin, tau
from engine.mesh import Batch, group, solid
from slot_reels import REEL_X, SHAFT_Y, SHAFT_Z

DISC_X = tuple(x + 0.115 for x in REEL_X)
STAR_X = tuple(x - 0.12 for x in REEL_X)


def build_mechanism(root):
    """Build kicker, governor, staggered pawls, feeler assembly, payout lever, and coin stack."""
    mech = group('InternalMechanism', root)

    # Pale backing plate behind governor & timing linkage for crisp silhouette contrast
    solid('TimingBacking', (0.0, 0.28, 0.72), (1.12, 0.03, 0.44), 'pale_backing', mech, bevel=0.004)

    # Kicker arm below star wheels
    kicker = group('KickerArm', mech, loc=(0.0, 0.04, 0.36))
    kb = Batch()
    kb.box((0.0, 0.0, 0.0), (0.72, 0.04, 0.04), 'blued_steel')
    for sx in STAR_X[:2]:
        kb.box((sx, -0.05, 0.06), (0.024, 0.09, 0.12), 'chrome')
    kb.make('KickerMesh', kicker, bevel=0.002)
    kf = Batch()
    kf.box((STAR_X[2], -0.05, 0.06), (0.032, 0.09, 0.12), 'chrome')
    kf.make('KickerFinger', kicker, bevel=0.002)

    # Fan governor on upper right against pale backing
    gov = group('FanGovernor', mech, loc=(0.44, 0.21, 0.80))
    gb = Batch()
    gb.rod((0.0, -0.04, 0.0), (0.0, 0.04, 0.0), 0.016, 'satin_steel', 12)
    gb.rod((0.0, -0.025, 0.0), (0.0, -0.01, 0.0), 0.058, 'brass', 20)
    for i in range(4):
        a = tau * i / 4
        gb.box((0.075 * cos(a), 0.02, 0.075 * sin(a)), (0.085, 0.008, 0.032),
               'satin_steel', rot=(0.3, a, 0.0))
    gb.make('GovernorMesh', gov, bevel=0.001)

    # Three staggered stop pawls above star wheels
    pawls = []
    for idx, sx in enumerate(STAR_X):
        p = group(f'Pawl_{idx}', mech, loc=(sx, SHAFT_Y - 0.03, SHAFT_Z + 0.21))
        pb = Batch()
        pb.box((0.0, 0.04, 0.0), (0.022, 0.14, 0.028), 'blued_steel')
        pb.box((0.0, 0.09, -0.032), (0.020, 0.032, 0.055), 'chrome')
        pb.make(f'PawlMesh_{idx}', p, bevel=0.002)
        pawls.append(p)

    # Feeler finger assembly (slides along Y to probe payout discs at z = SHAFT_Z)
    feeler = group('FeelerAssembly', mech, loc=(0.0, 0.14, 0.0))
    fb = Batch()
    fb.box((0.115, 0.0, SHAFT_Z), (0.68, 0.035, 0.035), 'satin_steel')
    for dx in DISC_X:
        # Probe pin pointing -Y toward the payout disc hole radius (z = SHAFT_Z)
        fb.rod((dx, 0.0, SHAFT_Z), (dx, -0.14, SHAFT_Z), 0.012, 'chrome', 12)
    # Vertical feeler arm descending to engage the horizontal payout lever
    fb.box((0.115, 0.0, 0.45), (0.035, 0.035, 0.34), 'chrome')
    fb.make('FeelerMesh', feeler, bevel=0.002)
    ft = Batch()
    ft.box((0.115, -0.03, 0.285), (0.046, 0.068, 0.042), 'brass')
    ft.make('FeelerTip', feeler, bevel=0.002)

    # Stationary travel reference bracket directly below feeler tip (never occludes from +X)
    ref = Batch()
    ref.box((0.115, 0.08, 0.235), (0.042, 0.18, 0.024), 'pale_backing')
    ref.box((0.115, 0.155, 0.252), (0.044, 0.012, 0.014), 'crimson')
    ref.box((0.115, 0.065, 0.252), (0.044, 0.012, 0.014), 'gold_sym')
    ref.make('TravelReference', mech)

    # Horizontal payout lever (pivots around Z when struck by feeler)
    lever = group('PayoutLever', mech, loc=(0.04, 0.02, 0.285))
    lb = Batch()
    lb.box((0.04, 0.03, 0.0), (0.18, 0.032, 0.028), 'blued_steel')
    lb.box((-0.05, -0.04, -0.02), (0.032, 0.11, 0.032), 'chrome')
    lb.make('PayoutLeverMesh', lever, bevel=0.002)

    # Coin tube & aged brass coin slide stack at lower front-left
    solid('CoinTube', (-0.18, -0.16, 0.39), (0.13, 0.13, 0.26), 'brass', mech, bevel=0.004)
    slide = group('CoinSlide', mech, loc=(-0.18, -0.16, 0.24))
    sb = Batch()
    sb.box((0.0, -0.06, 0.0), (0.16, 0.34, 0.026), 'brass')
    sb.box((0.0, -0.22, 0.015), (0.16, 0.03, 0.035), 'chrome')
    sb.make('CoinSlideMesh', slide, bevel=0.002)

    # 5 metered silver coins
    coins = []
    for i in range(5):
        c = group(f'Coin_{i}', mech, loc=(-0.18, -0.16, 0.26 + i * 0.016))
        cb = Batch()
        cb.rod((0.0, 0.0, -0.007), (0.0, 0.0, 0.007), 0.052, 'coin_silver', 20)
        cb.make(f'CoinMesh_{i}', c)
        coins.append(c)

    return dict(mech=mech, kicker=kicker, gov=gov, pawls=pawls,
                feeler=feeler, lever=lever, slide=slide, coins=coins)
