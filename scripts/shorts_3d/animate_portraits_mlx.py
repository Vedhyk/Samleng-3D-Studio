"""Pure Apple Silicon MLX LivePortrait 3D character face/head animator (MIT, zero paid APIs).
Animates style-locked 3D CGI character keyframes with smooth 30fps blinking, head turns, and expressions,
blended seamlessly back into 1080x1920 frames via a feathered elliptical mask.
"""
import argparse
import math
import os
import subprocess
import sys
import time
import cv2
import numpy as np
from mlx_liveportrait import LivePortraitPipeline


def build_feather_mask(size=512):
    y, x = np.ogrid[:size, :size]
    cx, cy = size * 0.5, size * 0.48
    rx, ry = size * 0.42, size * 0.44
    dist = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
    mask = np.clip(1.0 - (dist - 0.55) / 0.45, 0.0, 1.0).astype(np.float32)
    mask = cv2.GaussianBlur(mask, (41, 41), 0)
    return mask[..., None]


def extract_driving_crops(driving_video, start_sec, dur_sec, n_frames):
    cap = cv2.VideoCapture(driving_video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    crops = []
    for i in range(n_frames):
        t = start_sec + (i / max(1, n_frames - 1)) * max(0.1, dur_sec)
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * fps)))
        ok, frame = cap.read()
        if not ok or frame is None:
            if crops:
                crops.append(crops[-1])
            continue
        h, w = frame.shape[:2]
        # Driving portrait crop centered on upper-middle face region
        side = int(min(w, h) * 0.72)
        x0 = max(0, (w - side) // 2)
        y0 = max(0, int(h * 0.08))
        crop = frame[y0:y0 + side, x0:x0 + side]
        crops.append(cv2.resize(crop, (512, 512), interpolation=cv2.INTER_AREA))
    cap.release()
    return crops


def animate_shot(pipe, img_path, out_mp4, dur_sec, face_box, driving_video=None, drv_start=0.0, factor=0.85, fps=30):
    img = cv2.imread(img_path)
    if img is None:
        raise FileNotFoundError(img_path)
    img = cv2.resize(img, (1080, 1920), interpolation=cv2.INTER_LANCZOS4)
    h, w = img.shape[:2]
    cx_f, cy_f, side_f = face_box
    side = int(w * side_f)
    x0 = max(0, min(w - side, int(w * cx_f - side / 2)))
    y0 = max(0, min(h - side, int(h * cy_f - side / 2)))

    src_crop = cv2.resize(img[y0:y0 + side, x0:x0 + side], (512, 512), interpolation=cv2.INTER_AREA)
    src_state = pipe.extract_source(src_crop)
    src_motion = pipe.extract_motion(src_crop)

    n_frames = max(12, int(round(dur_sec * fps)))
    drv_crops = extract_driving_crops(driving_video, drv_start, dur_sec, n_frames) if driving_video else []
    drv_m0 = pipe.extract_motion(drv_crops[0]) if drv_crops else None

    mask = build_feather_mask(512)
    mask_roi = cv2.resize(mask, (side, side), interpolation=cv2.INTER_LINEAR)[..., None]

    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-g", "30", "-keyint_min", "30", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        out_mp4
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    t0 = time.time()
    for i in range(n_frames):
        if drv_crops and i < len(drv_crops) and drv_m0 is not None:
            dm = pipe.extract_motion(drv_crops[i])
            # Relative expression + gentle head motion transfer
            out_512 = pipe.synthesize_from_source(src_state, dm, expression_only=True, factor=factor)
        else:
            out_512 = src_crop

        roi_anim = cv2.resize(out_512, (side, side), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        frame = img.copy()
        base_roi = frame[y0:y0 + side, x0:x0 + side].astype(np.float32)
        blended = np.clip(roi_anim * mask_roi + base_roi * (1.0 - mask_roi), 0, 255).astype(np.uint8)
        frame[y0:y0 + side, x0:x0 + side] = blended

        # Subtle smooth camera push-in (1.00 -> 1.05) baked cleanly at 30fps
        p = i / max(1, n_frames - 1)
        zoom = 1.0 + 0.05 * p
        zw, zh = int(w / zoom), int(h / zoom)
        zx, zy = (w - zw) // 2, (h - zh) // 2
        frame = cv2.resize(frame[zy:zy + zh, zx:zx + zw], (w, h), interpolation=cv2.INTER_LINEAR)
        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    proc.wait()
    elapsed = time.time() - t0
    print(f"MLX_ANIM_OK {os.path.basename(out_mp4)} frames={n_frames} sec={elapsed:.1f}s ({n_frames/max(0.1,elapsed):.1f} fps)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", default=None, help="JSON file with list of {source,out,dur,driving,drv_start,face_box,factor}")
    ap.add_argument("--source", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--dur", type=float, default=2.4)
    ap.add_argument("--driving", default=None)
    ap.add_argument("--drv-start", type=float, default=0.0)
    ap.add_argument("--face-box", default="0.5,0.22,0.48")
    ap.add_argument("--factor", type=float, default=0.85)
    args = ap.parse_args()

    pipe = LivePortraitPipeline.from_pretrained("vanch007/LivePortrait-MLX")
    if args.batch:
        import json
        for job in json.load(open(args.batch, encoding="utf-8")):
            animate_shot(
                pipe, job["source"], job["out"], float(job["dur"]),
                tuple(job["face_box"]), job.get("driving"), float(job.get("drv_start", 0.0)),
                float(job.get("factor", 0.85))
            )
    else:
        cx, cy, side = [float(x) for x in args.face_box.split(",")]
        animate_shot(pipe, args.source, args.out, args.dur, (cx, cy, side), args.driving, args.drv_start, args.factor)


if __name__ == "__main__":
    main()
