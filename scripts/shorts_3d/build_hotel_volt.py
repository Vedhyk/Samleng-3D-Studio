"""Power in both directions. Use the hotel's original rig with a closing camera move."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_lift_power as hotel
import lift_power_action as action
from engine.camera import lens, ease

evaluate = hotel.evaluate
base_camera = action.camera


def camera(scene, frame, events, z):
    if frame < events['hotel']:
        return base_camera(scene, frame, events, z)
    travel = ease(frame, events['hotel'], events['outro'])
    close = ease(frame, events['outro'], events['end']-14)
    lens(scene, (.14, 0, 10.17-.34*travel-.34*close),
         .065-.22*travel+.32*close, .062+.063*travel-.05*close,
         10.99+1.57*travel+1.42*close, 68)


def setup(preview):
    scene, rig = hotel.setup(preview)
    rig['camera'] = camera
    return scene, rig


if __name__ == '__main__':
    hotel.main(setup)
