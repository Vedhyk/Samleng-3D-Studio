"""Per-stage timing & per-object mesh complexity profiler.

Adapted from Godot Engine's `editor_performance_profiler` and
`editor_visual_profiler` to surface render bottlenecks by stage and object.
"""
import contextlib
import json
import time
from pathlib import Path


class RenderProfiler:
    """Collects stage timings and object triangle/modifier hotspots."""

    def __init__(self):
        self.stages = []
        self.hotspots = []

    @contextlib.contextmanager
    def stage(self, name):
        """Time a named pipeline stage in milliseconds."""
        t0 = time.perf_counter()
        try:
            yield
        finally:
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            self.stages.append({'stage': str(name), 'duration_ms': dt_ms})

    def record_mesh_stats(self, mesh_items, top_n=8):
        """Rank mesh objects by triangle count and modifier cost.

        Each item in `mesh_items` is {'name': str, 'triangles': int, 'modifiers': list[str]}.
        """
        ranked = sorted(
            (
                {
                    'name': str(m['name']),
                    'triangles': int(m.get('triangles', 0)),
                    'modifiers': list(m.get('modifiers', [])),
                }
                for m in mesh_items
            ),
            key=lambda x: x['triangles'],
            reverse=True,
        )
        self.hotspots = ranked[:max(1, int(top_n))]
        return self.hotspots

    def report(self):
        """Return summary report with total stage time and heaviest mesh."""
        total_ms = round(sum(s['duration_ms'] for s in self.stages), 2)
        slowest = max(self.stages, key=lambda s: s['duration_ms'], default=None)
        return {
            'total_ms': total_ms,
            'slowest_stage': slowest,
            'stages': self.stages,
            'top_mesh_hotspots': self.hotspots,
        }

    def save(self, path):
        """Write profile_report.json to disk."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.report(), indent=2))
        return target
