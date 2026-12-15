"""Check the decoded silent studies and attach a human editorial decision."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from opening_export import verify


def frames(path):
    raw = subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(path),
                                   '-vf','scale=180:320','-pix_fmt','rgb24','-f','rawvideo','-'])
    return np.frombuffer(raw, dtype=np.uint8).reshape((-1,320,180,3))


def continuity(images):
    if len(images) < 30:
        raise ValueError('Incomplete opening')
    gray = images[:,32:288,9:171].astype(np.float32).mean(axis=3)
    diffs = np.abs(np.diff(gray,axis=0)).mean(axis=(1,2))
    if np.min(gray.std(axis=(1,2))) < 2:
        raise ValueError('Blank or nearly uniform frame')
    run = longest = 0
    for delta in diffs:
        run = run+1 if delta < .2 else 0
        longest = max(run, longest)
    return dict(longestStillTransitions=longest, firstSecondMoving=int((diffs[:29] >= .2).sum()),
                inspectHold=bool(longest >= 15))


def review(folder, decision):
    rows = json.loads((folder/'review.json').read_text())
    if decision['selected'] not in 'ABC' or len(decision['selected']) != 1:
        raise ValueError('Select one candidate')
    result = {}
    for tag in 'ABC':
        path = folder/f'{tag}.mp4'
        note = decision['observations'][tag]
        if note['line'] != rows[tag]['line']:
            raise ValueError(f'Changed opening {tag}')
        verify(path,decision['frames'],(1080,1920))
        images = frames(path)
        if not 1 <= note['frame'] <= len(images) or not note['observation'].strip():
            raise ValueError(f'Missing review evidence for {tag}')
        stats = continuity(images)
        if stats['inspectHold'] and not note.get('holdReason'):
            raise ValueError(f'Inspect still interval in {tag}')
        result[tag] = dict(**note,**stats,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    report = dict(selected=decision['selected'], reason=decision['reason'],
                  evidence='Decoded frame checks and editorial review only', candidates=result)
    (folder/'decision.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('decision', type=Path)
    args = parser.parse_args()
    print(json.dumps(review(args.folder,json.loads(args.decision.read_text())),indent=2))
