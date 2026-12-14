"""Renders silky 30fps Blender 5.3.1 EEVEE 3D macro mechanism clips for MITM Shots 6, 11, 12, 17, 23.
Each clip has true physical 3D animation: snapping padlock shackles, smooth camera orbits, hinged lid opening,
and the dark-lit 'SAMLENG 3D' lockbox on the glowing laptop revealing the D-BANK card.
"""
import json
import math
import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from studio import animate_lighting_mood, kf_hide, kf_loc_rot, setup_zackd_studio
from props import build_desk, build_hacker_laptop, build_lockbox, build_padlock

FPS = 30


def render_clip(clip_name, dur_sec, out_dir, build_fn, dark=False):
    frames = max(18, int(round(dur_sec * FPS)))
    scene, cam, target, lights, cmat, bg = setup_zackd_studio(
        total_frames=frames, fps=FPS, samples=16, fast_preview=False
    )
    animate_lighting_mood(1, cmat, bg, lights, dark=dark)
    build_fn(scene, cam, target, frames)

    clip_dir = os.path.join(out_dir, clip_name)
    os.makedirs(clip_dir, exist_ok=True)
    scene.render.filepath = os.path.join(clip_dir, "f_")
    bpy.ops.render.render(animation=True)
    print(f"CLIP_DONE {clip_name} {frames}")


def clip_06_blue_lock(scene, cam, target, n):
    build_desk("D", loc=(0, 0, 0))
    build_lockbox(brand_tag="SAMLENG 3D", loc=(0, 0, 0.77))
    lb = build_padlock("Blue", "#2563EB", loc=(0.0, -0.145, 0.86))
    kf_loc_rot(lb["shackle"], 1, loc=(0, 0, 0.078))
    kf_loc_rot(lb["shackle"], max(4, n // 3), loc=(0, 0, 0.078))
    kf_loc_rot(lb["shackle"], max(8, n // 2), loc=(0, 0, 0.040))
    kf_loc_rot(lb["root"], max(8, n // 2), loc=(0.0, -0.145, 0.852), rot_deg=(4, 0, 0))
    kf_loc_rot(lb["root"], max(12, n // 2 + 5), loc=(0.0, -0.145, 0.86), rot_deg=(0, 0, 0))
    kf_loc_rot(cam, 1, loc=(0.14, -0.78, 1.04))
    kf_loc_rot(cam, n, loc=(-0.06, -0.62, 0.98))
    kf_loc_rot(target, 1, loc=(0.0, -0.08, 0.87))
    kf_loc_rot(target, n, loc=(0.0, -0.10, 0.87))


def clip_12_two_locks_orbit(scene, cam, target, n):
    build_desk("D", loc=(0, 0, 0))
    build_lockbox(brand_tag="SAMLENG 3D", loc=(0, 0, 0.77))
    build_padlock("Blue", "#2563EB", loc=(-0.048, -0.145, 0.86))
    lp = build_padlock("Pink", "#EC4899", loc=(0.048, -0.145, 0.86))
    kf_loc_rot(lp["shackle"], 1, loc=(0, 0, 0.075))
    kf_loc_rot(lp["shackle"], max(6, n // 3), loc=(0, 0, 0.040))
    kf_loc_rot(cam, 1, loc=(0.34, -0.72, 1.16))
    kf_loc_rot(cam, n, loc=(-0.30, -0.68, 1.12))
    kf_loc_rot(target, 1, loc=(0.0, -0.05, 0.88))
    kf_loc_rot(target, n, loc=(0.0, -0.05, 0.88))


def clip_17_white_lock_snap(scene, cam, target, n):
    build_desk("D", loc=(0, 0, 0))
    build_lockbox(brand_tag="SAMLENG 3D", loc=(0, 0, 0.77))
    build_padlock("Blue", "#2563EB", loc=(-0.048, -0.145, 0.86))
    lw = build_padlock("White", "#F8FAFC", loc=(0.048, -0.145, 0.86))
    kf_loc_rot(lw["shackle"], 1, loc=(0, 0, 0.080))
    kf_loc_rot(lw["shackle"], max(5, n // 3), loc=(0, 0, 0.040))
    kf_loc_rot(lw["root"], max(5, n // 3), loc=(0.048, -0.145, 0.850), rot_deg=(5, 0, 0))
    kf_loc_rot(lw["root"], max(10, n // 3 + 5), loc=(0.048, -0.145, 0.860), rot_deg=(0, 0, 0))
    kf_loc_rot(cam, 1, loc=(0.24, -0.74, 1.06))
    kf_loc_rot(cam, n, loc=(0.04, -0.58, 0.98))
    kf_loc_rot(target, 1, loc=(0.02, -0.08, 0.87))
    kf_loc_rot(target, n, loc=(0.03, -0.10, 0.87))


def clip_23_dark_laptop_punchline(scene, cam, target, n):
    build_desk("D", loc=(0, 0, 0))
    laptop = build_hacker_laptop(loc=(0, 0, 0.76))
    box = build_lockbox(brand_tag="SAMLENG 3D", loc=(0, -0.02, 0.79))
    kf_loc_rot(box["lid"], 1, rot_deg=(0, 0, 0))
    kf_loc_rot(box["lid"], max(6, n // 4), rot_deg=(0, 0, 0))
    kf_loc_rot(box["lid"], max(18, int(n * 0.65)), rot_deg=(105, 0, 0))
    kf_loc_rot(laptop["card"], 1, loc=(0, -0.02, 0.08), rot_deg=(0, 0, 0))
    kf_loc_rot(laptop["card"], max(10, n // 3), loc=(0, -0.02, 0.08), rot_deg=(0, 0, 0))
    kf_loc_rot(laptop["card"], max(24, int(n * 0.78)), loc=(0, -0.02, 0.27), rot_deg=(18, 0, 22))
    kf_loc_rot(cam, 1, loc=(0.34, -0.92, 1.38))
    kf_loc_rot(cam, n, loc=(0.08, -0.72, 1.24))
    kf_loc_rot(target, 1, loc=(0.0, 0.0, 0.90))
    kf_loc_rot(target, n, loc=(0.0, 0.0, 0.96))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    timings_path, out_dir = argv[0], argv[1]
    shots = json.load(open(timings_path, encoding="utf-8"))["shotTimings"]

    render_clip("clip_06", shots[5]["durationSec"], out_dir, clip_06_blue_lock, dark=False)
    render_clip("clip_12", shots[11]["durationSec"], out_dir, clip_12_two_locks_orbit, dark=False)
    render_clip("clip_17", shots[16]["durationSec"], out_dir, clip_17_white_lock_snap, dark=False)
    render_clip("clip_23", shots[22]["durationSec"], out_dir, clip_23_dark_laptop_punchline, dark=True)


if __name__ == "__main__":
    main()
