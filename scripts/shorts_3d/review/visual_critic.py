"""Independent Visual Critic for Samleng 3D Studio V5 (FAIL -> Diagnose -> Fix -> Render Again)."""
import csv
import json
from pathlib import Path

from platform_safe_zones import check_caption_dwell, check_point_safe, detect_static_holds
from review.shot_pacing_gate import check_tts_punctuation_leaks
from review.spatial_checks import check_buried_objects, check_geometry_budget


def _load_json(path):
    return json.loads(path.read_text()) if path.is_file() else None


def _audit_frames_csv(csv_path):
    """Read core_change column from frames.csv and detect dead-air static holds."""
    if not csv_path.is_file():
        return []
    with csv_path.open(newline='') as handle:
        deltas = [float(row['core_change']) for row in csv.DictReader(handle)]
    return detect_static_holds(deltas)


def _audit_preview_images(preview_dir, preview_info):
    """Sample rendered JPEG frames to catch blank/flat (std < 4.5) or frozen (diff < 1.2) output."""
    candidates = []
    if preview_info and isinstance(preview_info.get('files'), list):
        candidates = [Path(p) for p in preview_info['files'] if str(p).lower().endswith(('.jpg', '.jpeg', '.png')) and Path(p).is_file()]
    if not candidates:
        candidates = sorted(preview_dir.glob('frame_*.jpg'))
    if len(candidates) < 2:
        return []
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        return []

    step = max(1, len(candidates) // 5)
    sampled = candidates[::step][:5]
    arrays = []
    issues = []
    for img_path in sampled:
        with Image.open(img_path) as im:
            arr = np.asarray(im.convert('RGB').resize((180, 320)), dtype=np.float32)
        if float(arr.std()) < 4.5:
            issues.append({
                'category': 'blank_frame',
                'frame': 1,
                'defect': f'Flat or blank frame detected in {img_path.name} (std < 4.5)',
                'fix_action': 'Check camera clipping, lighting exposure, and world background.',
            })
        arrays.append(arr)
    if len(arrays) >= 2:
        max_diff = max(float(np.abs(arrays[i] - arrays[i - 1]).mean()) for i in range(1, len(arrays)))
        if max_diff < 1.2:
            issues.append({
                'category': 'frozen_sequence',
                'frame': 1,
                'defect': f'Sampled frames appear frozen (maxDiff={max_diff:.2f} < 1.2)',
                'fix_action': 'Verify animation keyframes and camera rig motion.',
            })
    return issues


def critique_episode(preview_dir, require_review=True):
    """Audit preview artifacts independently and emit critic_report.json."""
    preview_dir = Path(preview_dir)
    diagnoses = []
    preview_info = _load_json(preview_dir / 'preview.json')
    review_info = _load_json(preview_dir / 'review.json')
    audit_info = _load_json(preview_dir / 'audit.json')
    motion_info = _load_json(preview_dir / 'motion_proof.json')

    if not preview_info:
        diagnoses.append({
            'category': 'preview',
            'frame': 1,
            'defect': 'Missing preview.json',
            'fix_action': 'Run --preview before critique.',
        })
    if require_review:
        if not review_info or not preview_info or review_info.get('media') != preview_info.get('media'):
            diagnoses.append({
                'category': 'review_gate',
                'frame': 1,
                'defect': 'Missing or stale review.json for current preview media',
                'fix_action': 'Inspect preview frames and submit evidence-backed --review observations.',
            })
        elif not isinstance(review_info.get('observations'), dict) or set(review_info['observations']) != {
            'hook', 'mechanism', 'framing', 'audio'
        }:
            diagnoses.append({
                'category': 'review_gate',
                'frame': 1,
                'defect': 'Incomplete review observations',
                'fix_action': 'Provide all 4 evidence-backed review observations.',
            })

    if audit_info:
        lufs = audit_info.get('i')
        tp = audit_info.get('tp')
        if lufs is not None and not (-13.6 <= lufs <= -12.8):
            diagnoses.append({
                'category': 'audio_loudness',
                'frame': 1,
                'defect': f'Integrated loudness {lufs} LUFS out of [-13.6, -12.8] range',
                'fix_action': 'Re-master audio stem gain in episode_audio.py.',
            })
        if tp is not None and tp > -1.0:
            diagnoses.append({
                'category': 'audio_true_peak',
                'frame': 1,
                'defect': f'True peak {tp} dBTP exceeds -1.0 dBTP',
                'fix_action': 'Lower limiter ceiling in mastering.',
            })
        for name, ev in audit_info.get('events', {}).items():
            if 'roiDelta' in ev and ev['roiDelta'] < 1.0:
                frame = motion_info[name]['frame'] if motion_info and name in motion_info else 1
                diagnoses.append({
                    'category': 'motion_qa',
                    'frame': frame,
                    'defect': f'Static target ROI for event "{name}" (roiDelta={ev["roiDelta"]})',
                    'fix_action': f'Animate target object for "{name}" or fix camera occlusion.',
                })

    if motion_info:
        for name, item in motion_info.items():
            if item.get('displacementPx', 0) <= 0:
                diagnoses.append({
                    'category': 'motion_probe',
                    'frame': item.get('frame', 1),
                    'defect': f'Zero screen-space displacement for "{name}"',
                    'fix_action': f'Verify kinematics for {item.get("object", name)}.',
                })

    for hold in _audit_frames_csv(preview_dir / 'frames.csv'):
        diagnoses.append({
            'category': 'static_hold',
            'frame': hold['startFrame'],
            'defect': f'Dead air static hold ({hold["durationSec"]}s, F{hold["startFrame"]}-F{hold["endFrame"]})',
            'fix_action': 'Add camera drift or secondary mechanism motion so no 1.2s span is frozen.',
        })

    timings_info = _load_json(preview_dir / 'timings.json')
    if timings_info:
        for fast in check_caption_dwell(timings_info.get('cards', [])):
            diagnoses.append({
                'category': 'caption_dwell',
                'frame': fast['frame'],
                'defect': f'Caption "{fast["text"]}" flashes for {fast["durationSec"]}s (< 0.35s)',
                'fix_action': 'Merge short caption card or extend dwell window in timings.',
            })
        profile = timings_info.get('production', {})
        events = timings_info.get('events', {})
        for note in profile.get('notes', []):
            a, _b, x, y, label, _color = note
            frame = events[a] if isinstance(a, str) and a in events else int(a)
            edges = check_point_safe(x, y)
            if edges:
                diagnoses.append({
                    'category': 'safe_zone',
                    'frame': frame,
                    'defect': f'Overlay "{label}" at ({x},{y}) enters {",".join(edges)} UI zone',
                    'fix_action': 'Move note inside 1080x1920 vertical_union safe bounds.',
                })

    diagnoses.extend(_audit_preview_images(preview_dir, preview_info))

    spatial_info = _load_json(preview_dir / 'spatial_audit.json')
    if spatial_info:
        for issue in check_buried_objects(spatial_info.get('bboxes', []), floor_z=spatial_info.get('floor_z', 0.0)):
            diagnoses.append({**issue, 'frame': 1})
        if 'total_triangles' in spatial_info:
            for issue in check_geometry_budget(spatial_info['total_triangles'], spatial_info.get('object_count', 0)):
                diagnoses.append({**issue, 'frame': 1})

    transcript_info = _load_json(preview_dir / 'transcript_check.json')
    if transcript_info:
        for leak in check_tts_punctuation_leaks(
            transcript_info.get('transcript', ''),
            transcript_info.get('source', ''),
        ):
            diagnoses.append({
                'category': 'tts_punctuation_leak',
                'frame': 1,
                'defect': leak['message'],
                'fix_action': 'Strip or normalize punctuation before Edge-TTS synthesis.',
            })

    report = {
        'verdict': 'PASS' if not diagnoses else 'FAIL',
        'diagnosis_count': len(diagnoses),
        'diagnoses': diagnoses,
        'checked': {
            'preview': bool(preview_info),
            'review': bool(review_info),
            'audit': bool(audit_info),
            'motion_proof': bool(motion_info),
        },
    }
    (preview_dir / 'critic_report.json').write_text(json.dumps(report, indent=2))
    return report
