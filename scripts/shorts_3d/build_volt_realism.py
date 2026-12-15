"""Opt-in full episode builder using the original Hotel Volt edit and rig."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_hotel_volt as volt
from build_lift_power import main, evaluate
from volt_realism import dress


def setup(preview):
    scene, rig = volt.setup(preview)
    dress(scene, rig)
    return scene, rig


if __name__ == '__main__':
    main(setup)
