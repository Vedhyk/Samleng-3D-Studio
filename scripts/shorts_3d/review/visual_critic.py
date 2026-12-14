"""Independent Visual Critic for Samleng 3D Studio V5 (FAIL -> Diagnose -> Fix -> Render Again)."""
import json
from pathlib import Path


def _load_json(path):
    return json.loads(path.read_text()) if path.is_file() else None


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
