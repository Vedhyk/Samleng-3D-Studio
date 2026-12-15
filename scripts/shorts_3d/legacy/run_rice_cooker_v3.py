"""Rice Cooker Curie-Point Magnet V3 Runner (Gates 1-5 via v3_engine.py)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import v3_engine

SCENE = HERE / 'build_rice_cooker_v3.py'

# 3-Act V3 Script: Opens with "When", zero em-dashes, 103C Curie-point physics, stops on Twist payoff!
BEATS = [
    (0.0, 7.5, 'hook', 'When you press down a rice cooker switch,|it has zero timer and zero computer.|So how does it know your rice is done?'),
    (7.5, 16.5, 'boil', 'Under the pot sits a magnet|holding the heater on.|While water boils inside, steam keeps the metal locked|at 100 degrees Celsius.'),
    (16.5, 25.5, 'spike', 'But the problem is,|rice absorbs every last drop.|With no water left to cool the base,|the pot suddenly spikes past 103 degrees.'),
    (25.5, 35.0, 'curie', 'Here is the trick.|That bottom magnet is a special ferrite alloy.|Above 103 degrees, heat scrambles its atoms|so it stops being magnetic.'),
    (35.0, 44.0, 'snap', 'A steel spring snaps the lever up|and cuts full power.|Then a backup thermostat holds it warm|at a safe 65 degrees.'),
    (44.0, 54.0, 'twist', 'The only catch is, what if you heat only oil?|Oil jumps past 103 degrees in seconds,|so the magnet trips early before anything burns.|Pure physics beats a microchip.'),
]

POPUPS = [
    (11.5, 15.5, '100C BOIL LOCK', '&H00FFCC33', -4),
    (21.5, 25.2, '103C CURIE SPIKE!', '&H003344FF', 5),
    (36.0, 40.5, '65C KEEP WARM', '&H0044FF55', -3),
]

FOLEY_CUES = [
    (0.9, 'pop'),
    (8.0, 'water'),
    (21.5, 'zap'),
    (35.2, 'boom'),
    (36.0, 'levelup'),
    (45.0, 'pop'),
]

def main():
    preview = '--preview' in sys.argv
    v3_engine.run_v3_episode('rice-cooker-v3', SCENE, BEATS, POPUPS, FOLEY_CUES, preview=preview, workers=2)


if __name__ == '__main__':
    main()
