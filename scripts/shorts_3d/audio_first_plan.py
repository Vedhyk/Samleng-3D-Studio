"""Audio-first timeline builder for 3D Shorts: derives shot and card frames from measured speech."""
import math


def build_audio_first_timeline(
    segments,
    fps=30,
    lead_in_sec=0.30,
    inter_gap_sec=0.15,
    outro_tail_sec=0.80,
):
    """Build frame-accurate shots, cards, and takes from measured speech segments.

    Each segment dict requires:
      - shot: str (shot name)
      - cards: list[dict] with {'text': str, 'duration_sec': float}
    Optional per-segment keys:
      - lead_in_sec: float override before first card in this shot
      - tail_sec: float override after last card in this shot
      - picture: str, audio: str
    """
    if not segments:
        raise ValueError('segments must be non-empty')

    cursor = 1
    shots = []
    cards = []
    takes = []
    card_id = 1
    lead_frames = max(1, round(lead_in_sec * fps))
    gap_frames = max(1, round(inter_gap_sec * fps))
    outro_frames = max(1, round(outro_tail_sec * fps))

    for idx, seg in enumerate(segments):
        shot_name = seg['shot']
        seg_cards = seg.get('cards') or []
        if not seg_cards:
            raise ValueError(f'Segment {shot_name} requires at least one card')

        shot_first = cursor
        pre = max(0, round(seg.get('lead_in_sec', lead_in_sec) * fps)) if idx > 0 or 'lead_in_sec' in seg else lead_frames
        c_cursor = shot_first + pre
        take_ids = []

        for c_idx, c in enumerate(seg_cards):
            dur_frames = max(12, math.ceil(float(c['duration_sec']) * fps))
            c_first = c_cursor
            c_last = c_first + dur_frames - 1
            cards.append({
                'id': card_id,
                'shot': shot_name,
                'first': c_first,
                'last': c_last,
                'text': c['text'],
            })
            take_ids.append(card_id)
            card_id += 1
            c_cursor = c_last + (2 if c_idx + 1 < len(seg_cards) else 1)

        is_last = idx == len(segments) - 1
        default_tail = outro_frames if is_last else gap_frames
        tail = max(1, round(seg.get('tail_sec', default_tail / fps) * fps))
        shot_last = c_cursor + tail - 1

        shots.append({
            'shot': shot_name,
            'first': shot_first,
            'last': shot_last,
            'picture': seg.get('picture', ''),
            'audio': seg.get('audio', ''),
        })
        takes.append(take_ids)
        cursor = shot_last + 1

    return {
        'fps': fps,
        'frames': cursor - 1,
        'shots': shots,
        'cards': cards,
        'takes': takes,
    }
