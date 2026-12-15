"""Programmatic 3D spatial & budget QA checks.

Adapted from Pascal Editor's `author-scene-checks.ts` (`BURIED_M`) and
`compile.ts` (`GEOMETRY_SCRIPT_LIMITS`) to catch geometric defects without relying
on subjective LLM judgement.
"""

DEFAULT_BUDGETS = {
    'max_triangles': 300_000,
    'max_objects': 1_500,
    'buried_threshold_m': -0.2,
}


def check_buried_objects(bboxes, floor_z=0.0, threshold_m=-0.2):
    """Detect visible non-ground objects whose top Z lies below floor_z + threshold_m.

    `bboxes` is an iterable of dicts: {'name': str, 'min_z': float, 'max_z': float, ...}.
    """
    issues = []
    limit = float(floor_z) + float(threshold_m)
    for box in bboxes:
        if box.get('is_ground') or box.get('hide_render'):
            continue
        max_z = float(box['max_z'])
        if max_z < limit:
            issues.append({
                'category': 'buried_object',
                'object': box['name'],
                'defect': f"{box['name']} top Z={max_z:.3f}m is buried below {limit:.3f}m",
                'fix_action': f"Raise {box['name']} Z location or adjust floor_z.",
            })
    return issues


def check_aabb_overlaps(bboxes, min_penetration_m=0.015, ignore_pairs=None):
    """Detect non-trivial 3D AABB overlaps between distinct solid objects."""
    items = [b for b in bboxes if not b.get('hide_render') and not b.get('is_ground')]
    ignored = {frozenset(p) for p in (ignore_pairs or [])}
    overlaps = []
    eps = float(min_penetration_m)
    for i in range(len(items)):
        a = items[i]
        for j in range(i + 1, len(items)):
            b = items[j]
            if frozenset((a['name'], b['name'])) in ignored:
                continue
            dx = min(a['max_x'], b['max_x']) - max(a['min_x'], b['min_x'])
            dy = min(a['max_y'], b['max_y']) - max(a['min_y'], b['min_y'])
            dz = min(a['max_z'], b['max_z']) - max(a['min_z'], b['min_z'])
            if dx > eps and dy > eps and dz > eps:
                overlaps.append({
                    'category': 'mesh_overlap',
                    'objects': [a['name'], b['name']],
                    'penetration_m': round(min(dx, dy, dz), 4),
                    'defect': f"{a['name']} overlaps {b['name']} by {min(dx, dy, dz):.3f}m",
                    'fix_action': 'Separate part clearances or mark intentional contact as ignored.',
                })
    return overlaps


def check_geometry_budget(total_triangles, object_count, budgets=None):
    """Enforce triangle & object budgets (Pascal GEOMETRY_SCRIPT_LIMITS pattern)."""
    cfg = {**DEFAULT_BUDGETS, **(budgets or {})}
    issues = []
    if int(total_triangles) > int(cfg['max_triangles']):
        issues.append({
            'category': 'triangle_budget',
            'defect': f"Scene triangles {total_triangles:,} exceed budget {cfg['max_triangles']:,}",
            'fix_action': 'Reduce subdivision/bevel segments on secondary or background parts.',
        })
    if int(object_count) > int(cfg['max_objects']):
        issues.append({
            'category': 'object_budget',
            'defect': f"Scene object count {object_count} exceeds budget {cfg['max_objects']}",
            'fix_action': 'Join static sub-parts or use instancing.',
        })
    return issues
