"""Creative Director pre-code validation contract for Samleng 3D Studio V5."""

REQUIRED_QUESTIONS = (
    'curiosity',
    'visual_hook',
    'hidden_mechanism',
    'visual_proof',
    'creative_differentiation',
    'payoff',
    'weakest_shot',
)


def validate_failure_loops(brief, min_loops=2):
    """Validate iterative 'attempt -> failure -> fix' beats for high-retention engineering explainers."""
    loops = brief.get('failure_loops')
    if not isinstance(loops, list) or len(loops) < min_loops:
        raise ValueError(f'creative_brief.failure_loops must contain at least {min_loops} attempt->failure->fix cycles')
    for idx, loop in enumerate(loops):
        if not isinstance(loop, dict):
            raise ValueError(f'creative_brief.failure_loops[{idx}] must be an object')
        for field in ('attempt', 'failure', 'fix'):
            val = loop.get(field)
            if not isinstance(val, str) or len(val.strip()) < 6:
                raise ValueError(f'creative_brief.failure_loops[{idx}].{field} must be >= 6 chars')
    return True


def validate_creative_brief(brief, require_failure_loops=False):
    """Validate that creative decisions and 3+ concepts exist before scene coding."""
    if not isinstance(brief, dict):
        raise ValueError('creative_brief must be a JSON object')
    for key in REQUIRED_QUESTIONS:
        val = brief.get(key)
        if not isinstance(val, str) or len(val.strip()) < 10:
            raise ValueError(f'creative_brief.{key} must be a concrete answer (>= 10 chars)')
    concepts = brief.get('concepts')
    if not isinstance(concepts, list) or len(concepts) < 3:
        raise ValueError('creative_brief.concepts must list at least 3 distinct options')
    cleaned = []
    for idx, item in enumerate(concepts):
        if isinstance(item, str):
            title = item.strip()
        elif isinstance(item, dict):
            title = str(item.get('title', '')).strip()
        else:
            title = ''
        if len(title) < 6:
            raise ValueError(f'creative_brief.concepts[{idx}] must have a clear title')
        cleaned.append(title.lower())
    if len(set(cleaned)) < 3:
        raise ValueError('creative_brief.concepts must contain 3 distinct ideas')
    selected = brief.get('selected_concept')
    if not isinstance(selected, int) or not (0 <= selected < len(concepts)):
        raise ValueError('creative_brief.selected_concept must be a valid index into concepts')
    reason = brief.get('selection_reason', '')
    if not isinstance(reason, str) or len(reason.strip()) < 10:
        raise ValueError('creative_brief.selection_reason must explain why the concept was chosen')
    if require_failure_loops or 'failure_loops' in brief:
        validate_failure_loops(brief)
    return True
