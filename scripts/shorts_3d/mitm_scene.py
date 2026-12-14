"""23-shot smooth 30fps Blender EEVEE 3D animation for 'How A Man In The Middle Attack Works'.
Usage:
  blender -b -P scripts/shorts_3d/mitm_scene.py -- --timings <timings.json> --out <dir> --stills
  blender -b -P scripts/shorts_3d/mitm_scene.py -- --timings <timings.json> --out <dir> --final
"""
import json
import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from studio import animate_lighting_mood, kf_hide, kf_loc_rot, setup_zackd_studio
from characters import build_character, pose_character
from props import build_desk, build_hacker_laptop, build_heart_note, build_key, build_lockbox, build_padlock

FPS = 30


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {"timings": "", "out": "/tmp/mitm_3d", "mode": "stills", "samples": 12, "fast": False, "start": 0, "end": 0}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--timings", "--out") and i + 1 < len(argv):
            opts[a[2:]] = argv[i + 1]; i += 2
        elif a in ("--samples", "--start", "--end") and i + 1 < len(argv):
            opts[a[2:]] = int(argv[i + 1]); i += 2
        elif a == "--final": opts["mode"] = "final"; i += 1
        elif a == "--fast": opts["fast"] = True; i += 1
        else: i += 1
    return opts


def shot_cut(cam, target, f0, f1, cam0, cam1, tgt0, tgt1, lens=50):
    """Hard cut at f0 (CONSTANT), then silky Bezier push/orbit to f1-1."""
    if f0 > 1:
        kf_loc_rot(cam, f0 - 1, interp="CONSTANT")
        kf_loc_rot(target, f0 - 1, interp="CONSTANT")
    cam.data.lens = lens
    cam.data.keyframe_insert("lens", frame=f0)
    kf_loc_rot(cam, f0, loc=cam0, interp="BEZIER")
    kf_loc_rot(target, f0, loc=tgt0, interp="BEZIER")
    end_f = max(f0 + 1, f1 - 1)
    kf_loc_rot(cam, end_f, loc=cam1, interp="BEZIER")
    kf_loc_rot(target, end_f, loc=tgt1, interp="BEZIER")


def build_mitm_animation(timings_path, samples=12, fast=False):
    data = json.load(open(timings_path, encoding="utf-8"))
    shots = data["shotTimings"]
    total_frames = max(30, int(round(data["totalSec"] * FPS)))

    scene, cam, target, lights, cmat, bg = setup_zackd_studio(
        total_frames=total_frames, fps=FPS, samples=samples, fast_preview=fast
    )

    # Desks & Cast (Clean left-to-right spatial geography)
    for tag, x in (("You", -1.6), ("Friend", 0.0), ("Crush", 1.6)):
        build_desk(tag, loc=(x, -0.35, 0))
    build_desk("Hacker", loc=(0.0, 6.15, 0))

    you = build_character("You", "#2563EB", "#3E2716", style="boy", loc=(-1.6, 0.0, 0.0))
    friend = build_character("Friend", "#F1F5F9", "#5C3A21", style="spiky", loc=(0.0, 0.0, 0.0))
    crush = build_character("Crush", "#F472B6", "#6D412A", style="girl", loc=(1.6, 0.0, 0.0))
    hacker = build_character("Hacker", "#1E293B", "#0F172A", style="hoodie", loc=(0.0, 6.5, 0.0))

    # Hero Props
    note = build_heart_note(loc=(-1.6, -0.35, 0.80))
    box = build_lockbox(brand_tag="SAMLENG 3D", loc=(-1.6, -0.35, 0.77))
    lock_b = build_padlock("Blue", "#2563EB", loc=(-1.64, -0.49, 0.86))
    lock_p = build_padlock("Pink", "#EC4899", loc=(1.64, -0.49, 0.86))
    lock_w = build_padlock("White", "#F8FAFC", loc=(0.04, -0.49, 0.86))
    key_b = build_key("BlueKey", "#2563EB", loc=(-1.45, -0.35, 0.80))
    laptop = build_hacker_laptop(loc=(0.0, 6.15, 0.76))

    # Initial visibility & lighting at frame 1
    animate_lighting_mood(1, cmat, bg, lights, dark=False)
    for o in (box["root"], lock_b["root"], lock_p["root"], lock_w["root"], key_b, laptop["card"]):
        kf_hide(o, 1, True)
    kf_hide(note["root"], 1, False)

    def fr(idx):
        s = shots[idx - 1]
        return max(1, int(round(s["startSec"] * FPS)) + 1), max(2, int(round(s["endSec"] * FPS)))

    # --- BEAT 1 & 2: Hook & Failure (Shots 1-5) ---
    f0, f1 = fr(1)
    pose_character(you, f0, "hold_note", (8, 0, -6), "shy")
    pose_character(friend, f0, "rest", (0, 0, 12), "neutral")
    pose_character(crush, f0, "rest", (0, 0, 10), "happy")
    kf_loc_rot(note["root"], f0, loc=(-1.6, -0.32, 0.96), rot_deg=(35, 0, 0))
    kf_loc_rot(note["flap"], f0, rot_deg=(0, -165, 0))
    shot_cut(cam, target, f0, f1, (-1.6, -1.75, 1.38), (-1.55, -1.52, 1.34), (-1.6, -0.1, 1.24), (-1.6, -0.1, 1.22), 54)

    f0, f1 = fr(2)  # Pass note to friend
    pose_character(you, f0, "pass", (0, 0, -28), "shy")
    pose_character(friend, f0 + 6, "pass", (0, 0, 28), "smirk")
    kf_loc_rot(note["root"], f0, loc=(-1.3, -0.35, 0.96), rot_deg=(12, 0, 0))
    kf_loc_rot(note["root"], f1 - 4, loc=(-0.25, -0.35, 0.96), rot_deg=(12, 0, 0))
    shot_cut(cam, target, f0, f1, (-0.8, -2.55, 1.48), (-0.75, -2.35, 1.45), (-0.8, -0.1, 1.15), (-0.75, -0.1, 1.15), 46)

    f0, f1 = fr(3)  # Friend unfolds note
    pose_character(friend, f0, "hold_note", (14, 0, 0), "smirk")
    kf_loc_rot(note["root"], f0, loc=(0.0, -0.34, 0.98), rot_deg=(48, 0, 0))
    kf_loc_rot(note["flap"], f0, rot_deg=(0, -155, 0))
    kf_loc_rot(note["flap"], f1 - 5, rot_deg=(0, -10, 0))
    shot_cut(cam, target, f0, f1, (0.48, -1.25, 1.42), (0.36, -1.12, 1.38), (0.0, -0.25, 1.12), (0.0, -0.25, 1.10), 58)

    f0, f1 = fr(4)  # Friend laughs
    pose_character(friend, f0, "laugh", (-8, 0, 5), "laugh")
    pose_character(friend, f1 - 4, "laugh", (4, 0, -5), "laugh")
    shot_cut(cam, target, f0, f1, (0.05, -1.35, 1.45), (0.0, -1.18, 1.43), (0.0, 0.0, 1.32), (0.0, 0.0, 1.32), 62)

    f0, f1 = fr(5)  # Put note in box
    kf_hide(box["root"], f0, False)
    kf_loc_rot(box["root"], f0, loc=(-1.6, -0.35, 0.77))
    kf_loc_rot(box["lid"], f0, rot_deg=(95, 0, 0))
    kf_loc_rot(box["lid"], f1 - 4, rot_deg=(0, 0, 0))
    kf_loc_rot(note["root"], f0, loc=(-1.6, -0.35, 1.05), rot_deg=(0, 0, 0))
    kf_loc_rot(note["root"], f0 + 12, loc=(-1.6, -0.35, 0.85), rot_deg=(0, 0, 0))
    kf_hide(note["root"], f1 - 3, True)
    pose_character(you, f0, "open_box", (12, 0, 0), "neutral")
    shot_cut(cam, target, f0, f1, (-1.6, -1.65, 1.48), (-1.55, -1.45, 1.40), (-1.6, -0.25, 1.05), (-1.6, -0.28, 1.00), 52)

    # --- BEAT 3: Clever Physical Protocol (Shots 6-15) ---
    f0, f1 = fr(6)  # Macro: snap blue padlock
    kf_hide(lock_b["root"], f0, False)
    kf_loc_rot(box["root"], f0, loc=(-1.6, -0.35, 0.77))
    kf_loc_rot(lock_b["root"], f0, loc=(-1.60, -0.495, 0.85))
    kf_loc_rot(lock_b["shackle"], f0, loc=(0, 0, 0.075))
    kf_loc_rot(lock_b["shackle"], f0 + 8, loc=(0, 0, 0.040))
    shot_cut(cam, target, f0, f1, (-1.48, -1.06, 1.04), (-1.62, -0.92, 0.98), (-1.60, -0.44, 0.86), (-1.60, -0.44, 0.86), 68)

    f0, f1 = fr(7)  # Friend tugs locked box
    kf_loc_rot(box["root"], f0, loc=(0.0, -0.35, 0.77))
    kf_loc_rot(lock_b["root"], f0, loc=(-0.03, -0.49, 0.85))
    pose_character(friend, f0, "tug", (10, 0, 0), "confused")
    pose_character(friend, (f0 + f1) // 2, "open_box", (14, 0, -6), "confused")
    shot_cut(cam, target, f0, f1, (0.25, -1.75, 1.45), (0.15, -1.55, 1.40), (0.0, -0.20, 1.15), (0.0, -0.20, 1.15), 52)

    f0, f1 = fr(8)  # Crush tugs locked box
    kf_loc_rot(box["root"], f0, loc=(1.6, -0.35, 0.77))
    kf_loc_rot(lock_b["root"], f0, loc=(1.57, -0.49, 0.85))
    pose_character(crush, f0, "tug", (12, 0, 0), "confused")
    shot_cut(cam, target, f0, f1, (1.45, -1.75, 1.62), (1.52, -1.52, 1.52), (1.6, -0.20, 1.12), (1.6, -0.20, 1.12), 52)

    f0, f1 = fr(9)  # Pass key
    kf_hide(key_b, f0, False)
    kf_loc_rot(key_b, f0, loc=(-1.35, -0.35, 0.85), rot_deg=(0, 0, 20))
    kf_loc_rot(key_b, f1 - 4, loc=(-0.35, -0.35, 0.88), rot_deg=(0, 0, -25))
    shot_cut(cam, target, f0, f1, (-1.1, -1.15, 0.96), (-0.75, -1.08, 0.98), (-0.95, -0.35, 0.86), (-0.55, -0.35, 0.88), 64)

    f0, f1 = fr(10)  # Friend intercepts key
    kf_loc_rot(key_b, f0, loc=(0.0, -0.32, 1.05), rot_deg=(0, 35, 15))
    pose_character(friend, f0, "hold_note", (-4, 0, 0), "smirk")
    shot_cut(cam, target, f0, f1, (0.0, -1.55, 1.42), (0.0, -1.36, 1.38), (0.0, -0.1, 1.24), (0.0, -0.1, 1.24), 56)
    kf_hide(key_b, f1, True)

    f0, f1 = fr(11)  # Crush adds pink lock
    kf_hide(lock_p["root"], f0, False)
    kf_loc_rot(lock_p["root"], f0, loc=(1.64, -0.49, 0.85))
    kf_loc_rot(lock_p["shackle"], f0, loc=(0, 0, 0.068))
    kf_loc_rot(lock_p["shackle"], f0 + 10, loc=(0, 0, 0.040))
    shot_cut(cam, target, f0, f1, (1.72, -1.08, 0.98), (1.60, -0.94, 0.96), (1.60, -0.45, 0.86), (1.60, -0.45, 0.86), 70)

    f0, f1 = fr(12)  # Hero two-locks box
    kf_loc_rot(box["root"], f0, loc=(-1.6, -0.35, 0.77))
    kf_loc_rot(lock_b["root"], f0, loc=(-1.64, -0.49, 0.85))
    kf_loc_rot(lock_p["root"], f0, loc=(-1.56, -0.49, 0.85))
    shot_cut(cam, target, f0, f1, (-1.42, -1.08, 1.18), (-1.74, -1.04, 1.14), (-1.60, -0.38, 0.86), (-1.60, -0.38, 0.86), 66)

    f0, f1 = fr(13)  # You remove blue lock
    kf_loc_rot(lock_b["shackle"], f0, loc=(0, 0, 0.040))
    kf_loc_rot(lock_b["shackle"], f0 + 8, loc=(0, 0, 0.072))
    kf_loc_rot(lock_b["root"], f0 + 8, loc=(-1.64, -0.49, 0.85))
    kf_loc_rot(lock_b["root"], f1 - 3, loc=(-1.78, -0.58, 0.95))
    shot_cut(cam, target, f0, f1, (-1.66, -1.02, 0.98), (-1.60, -0.94, 0.96), (-1.62, -0.46, 0.87), (-1.62, -0.46, 0.87), 72)
    kf_hide(lock_b["root"], f1, True)

    f0, f1 = fr(14)  # Friend passes pink-locked box to Crush
    kf_loc_rot(box["root"], f0, loc=(0.2, -0.35, 0.77))
    kf_loc_rot(box["root"], f1 - 4, loc=(1.35, -0.35, 0.77))
    kf_loc_rot(lock_p["root"], f0, loc=(0.24, -0.49, 0.85))
    kf_loc_rot(lock_p["root"], f1 - 4, loc=(1.39, -0.49, 0.85))
    pose_character(friend, f0, "pass", (0, 0, -25), "neutral")
    shot_cut(cam, target, f0, f1, (0.8, -2.55, 1.48), (0.85, -2.35, 1.44), (0.8, -0.1, 1.15), (0.85, -0.1, 1.15), 46)

    f0, f1 = fr(15)  # Crush opens box & smiles
    kf_loc_rot(box["root"], f0, loc=(1.6, -0.35, 0.77))
    kf_loc_rot(lock_p["root"], f0, loc=(1.64, -0.49, 0.85))
    kf_loc_rot(lock_p["shackle"], f0 + 6, loc=(0, 0, 0.072))
    kf_hide(lock_p["root"], f0 + 12, True)
    kf_hide(note["root"], f0 + 10, False)
    kf_loc_rot(note["root"], f0 + 10, loc=(1.6, -0.35, 0.87), rot_deg=(10, 0, 0))
    kf_loc_rot(box["lid"], f0 + 8, rot_deg=(0, 0, 0))
    kf_loc_rot(box["lid"], f1 - 6, rot_deg=(102, 0, 0))
    pose_character(crush, f0, "open_box", (10, 0, 0), "happy")
    shot_cut(cam, target, f0, f1, (1.58, -1.68, 1.46), (1.60, -1.42, 1.40), (1.6, -0.22, 1.15), (1.6, -0.22, 1.15), 54)

    # --- BEAT 4: Twist / Hidden Flaw (Shots 16-20) ---
    f0, f1 = fr(16)  # Friend scheming
    kf_hide(note["root"], f0, True)
    kf_loc_rot(box["lid"], f0, rot_deg=(0, 0, 0))
    pose_character(friend, f0, "scheme", (6, 0, 0), "scheme")
    pose_character(friend, f1 - 3, "scheme", (10, 0, 4), "scheme")
    shot_cut(cam, target, f0, f1, (0.0, -1.48, 1.44), (0.0, -1.16, 1.40), (0.0, 0.0, 1.32), (0.0, 0.0, 1.34), 60)

    f0, f1 = fr(17)  # Friend snaps white lock next to blue lock
    kf_loc_rot(box["root"], f0, loc=(0.0, -0.35, 0.77))
    kf_hide(lock_b["root"], f0, False)
    kf_hide(lock_w["root"], f0, False)
    kf_loc_rot(lock_b["root"], f0, loc=(-0.04, -0.49, 0.85))
    kf_loc_rot(lock_b["shackle"], f0, loc=(0, 0, 0.040))
    kf_loc_rot(lock_w["root"], f0, loc=(0.04, -0.49, 0.85))
    kf_loc_rot(lock_w["shackle"], f0, loc=(0, 0, 0.072))
    kf_loc_rot(lock_w["shackle"], f0 + 8, loc=(0, 0, 0.040))
    shot_cut(cam, target, f0, f1, (0.14, -1.04, 0.98), (0.02, -0.90, 0.95), (0.02, -0.46, 0.86), (0.02, -0.46, 0.86), 72)

    f0, f1 = fr(18)  # Passes back to You (fooled)
    kf_loc_rot(box["root"], f0, loc=(-0.25, -0.35, 0.77))
    kf_loc_rot(box["root"], f1 - 3, loc=(-1.35, -0.35, 0.77))
    kf_loc_rot(lock_b["root"], f0, loc=(-0.29, -0.49, 0.85))
    kf_loc_rot(lock_b["root"], f1 - 3, loc=(-1.39, -0.49, 0.85))
    kf_loc_rot(lock_w["root"], f0, loc=(-0.21, -0.49, 0.85))
    kf_loc_rot(lock_w["root"], f1 - 3, loc=(-1.31, -0.49, 0.85))
    pose_character(you, f0, "hold_note", (0, 0, -18), "happy")
    shot_cut(cam, target, f0, f1, (-0.8, -2.5, 1.48), (-0.85, -2.3, 1.44), (-0.8, -0.1, 1.15), (-0.85, -0.1, 1.15), 46)

    f0, f1 = fr(19)  # You remove blue lock, leaving white lock
    kf_loc_rot(box["root"], f0, loc=(-1.6, -0.35, 0.77))
    kf_loc_rot(lock_b["root"], f0, loc=(-1.64, -0.49, 0.85))
    kf_loc_rot(lock_w["root"], f0, loc=(-1.56, -0.49, 0.85))
    kf_loc_rot(lock_b["shackle"], f0 + 6, loc=(0, 0, 0.072))
    kf_loc_rot(lock_b["root"], f1 - 3, loc=(-1.78, -0.60, 0.98))
    shot_cut(cam, target, f0, f1, (-1.62, -1.04, 1.00), (-1.56, -0.92, 0.96), (-1.60, -0.46, 0.87), (-1.58, -0.46, 0.87), 72)
    kf_hide(lock_b["root"], f1, True)

    f0, f1 = fr(20)  # Friend unlocks white lock & swings lid wide open
    kf_loc_rot(box["root"], f0, loc=(0.0, -0.35, 0.77))
    kf_loc_rot(lock_w["root"], f0, loc=(0.04, -0.49, 0.85))
    kf_loc_rot(lock_w["shackle"], f0 + 6, loc=(0, 0, 0.072))
    kf_hide(lock_w["root"], f0 + 12, True)
    kf_hide(note["root"], f0 + 8, False)
    kf_loc_rot(note["root"], f0 + 8, loc=(0.0, -0.35, 0.87), rot_deg=(0, 0, 0))
    kf_loc_rot(box["lid"], f0 + 6, rot_deg=(0, 0, 0))
    kf_loc_rot(box["lid"], f1 - 4, rot_deg=(105, 0, 0))
    pose_character(friend, f0, "open_box", (14, 0, 0), "smirk")
    shot_cut(cam, target, f0, f1, (0.0, -1.25, 1.65), (0.0, -1.05, 1.50), (0.0, -0.32, 0.92), (0.0, -0.32, 0.92), 58)

    # --- BEAT 5: Dark Blue-Grey Hacker Reveal (Shots 21-23) ---
    f0, f1 = fr(21)
    animate_lighting_mood(f0 - 1, cmat, bg, lights, dark=False)
    animate_lighting_mood(f0, cmat, bg, lights, dark=True)
    pose_character(hacker, f0, "scheme", (10, 0, 0), "scheme")
    pose_character(hacker, f1 - 3, "scheme", (6, 0, -5), "scheme")
    shot_cut(cam, target, f0, f1, (0.0, 4.95, 1.46), (0.0, 5.18, 1.42), (0.0, 6.42, 1.25), (0.0, 6.42, 1.25), 54)

    f0, f1 = fr(22)  # OTS glowing green SECURE laptop
    shot_cut(cam, target, f0, f1, (-0.32, 6.55, 1.32), (-0.18, 6.48, 1.26), (0.0, 6.08, 0.94), (0.0, 6.08, 0.94), 60)

    f0, f1 = fr(23)  # Punchline: lockbox on laptop opens to glowing D-BANK card
    kf_hide(note["root"], f0, True)
    kf_hide(laptop["card"], f0, False)
    kf_loc_rot(box["root"], f0, loc=(0.0, 6.12, 0.79))
    kf_loc_rot(box["lid"], f0, rot_deg=(0, 0, 0))
    kf_loc_rot(box["lid"], f0 + 18, rot_deg=(105, 0, 0))
    kf_loc_rot(laptop["card"], f0, loc=(0.0, 0.0, 0.08))
    kf_loc_rot(laptop["card"], f0 + 22, loc=(0.0, 0.0, 0.24), rot_deg=(15, 0, 20))
    shot_cut(cam, target, f0, f1, (0.28, 5.32, 1.36), (0.12, 5.48, 1.26), (0.0, 6.12, 0.92), (0.0, 6.12, 0.96), 62)

    return scene, shots


def main():
    opts = parse_args()
    os.makedirs(opts["out"], exist_ok=True)
    scene, shots = build_mitm_animation(opts["timings"], samples=opts["samples"], fast=opts["fast"])
    frames_dir = os.path.join(opts["out"], "frames")
    os.makedirs(frames_dir, exist_ok=True)

    if opts["mode"] == "stills":
        picks = [1, 3, 6, 8, 12, 15, 17, 21, 23]
        for idx in picks:
            s = shots[idx - 1]
            frame = max(1, int(round((s["startSec"] + min(0.45, s["durationSec"] * 0.5)) * FPS)))
            scene.frame_set(frame)
            scene.render.filepath = os.path.join(frames_dir, f"still_{idx:02d}.png")
            bpy.ops.render.render(write_still=True)
        print("STILLS_DONE", len(picks))
    else:
        if opts["start"] > 0: scene.frame_start = opts["start"]
        if opts["end"] > 0: scene.frame_end = min(scene.frame_end, opts["end"])
        scene.render.filepath = os.path.join(frames_dir, "frame_")
        bpy.ops.render.render(animation=True)
        print("FINAL_FRAMES_DONE", scene.frame_start, scene.frame_end)


if __name__ == "__main__":
    main()
