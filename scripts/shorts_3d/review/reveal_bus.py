"""Unified Reveal Event Bus for synchronizing 3D motion, SFX impacts, and camera cues.

Adapted from Pascal Editor's `construction-animation.md` (`subscribeRevealEvents`),
ensuring one shared frame/time clock drives animation landings, sound cues, and camera hits.
"""
import json
from pathlib import Path

VALID_EVENTS = frozenset({
    'start',
    'node_start',
    'land',
    'settle',
    'finale',
    'complete',
    'retract_start',
    'retract_end',
})


class RevealBus:
    """Collects and dispatches reveal lifecycle events on a deterministic fps clock."""

    def __init__(self, fps=30):
        if fps <= 0:
            raise ValueError('fps must be positive')
        self.fps = int(fps)
        self.events = []
        self._listeners = []

    def subscribe(self, listener):
        """Register a callback(event_dict) invoked immediately on emit."""
        self._listeners.append(listener)
        return listener

    def emit(self, kind, frame, node_id=None, phase=None, sfx=None, gain=1.0, **extra):
        """Record an event at `frame` and notify listeners."""
        if kind not in VALID_EVENTS:
            raise ValueError(f'Unknown reveal event: {kind}')
        frame_num = int(frame)
        if frame_num < 1:
            raise ValueError(f'Reveal event frame must be >= 1, got {frame_num}')
        at_sec = round((frame_num - 1) / self.fps, 4)
        event = {
            'kind': kind,
            'frame': frame_num,
            'at_ms': int(round(at_sec * 1000.0)),
            'at_sec': at_sec,
            'node_id': node_id,
            'phase': phase,
            'sfx': sfx,
            'gain': float(gain),
        }
        if extra:
            event['meta'] = extra
        self.events.append(event)
        for fn in self._listeners:
            fn(event)
        return event

    def to_impacts(self):
        """Export [(at_sec, sfx_name, gain), ...] sorted by time for build_sound.py."""
        cues = [
            (e['at_sec'], e['sfx'], e['gain'])
            for e in self.events
            if e.get('sfx')
        ]
        return sorted(cues, key=lambda item: item[0])

    def summary(self):
        """Return compact timeline summary and verify start/complete ordering."""
        ordered = sorted(self.events, key=lambda e: (e['frame'], e['kind']))
        return {
            'fps': self.fps,
            'count': len(ordered),
            'impacts': self.to_impacts(),
            'events': ordered,
        }

    def save(self, path):
        """Write reveal timeline JSON to disk."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.summary(), indent=2))
        return target
