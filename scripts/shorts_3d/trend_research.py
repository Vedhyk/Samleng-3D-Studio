"""Google Trends & YouTube Search Intent research helper for Samleng 3D Studio."""
import argparse
import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

TRENDS_RSS_URL = 'https://trends.google.com/trending/rss?geo={geo}'
YT_SUGGEST_URL = 'https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&q={q}'
TRENDS_NS = {'ht': 'https://trends.google.com/trending/rss'}


def fetch_google_trends_rss(geo='US', timeout=8, limit=20):
    """Fetch current Google Trends daily RSS items for `geo` (no API key required)."""
    url = TRENDS_RSS_URL.format(geo=urllib.parse.quote(str(geo).upper()))
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    root = ET.fromstring(raw)
    items = []
    for item in root.findall('.//item')[:limit]:
        title = (item.findtext('title') or '').strip()
        traffic = (item.findtext('ht:approx_traffic', namespaces=TRENDS_NS) or '').strip()
        pub_date = (item.findtext('pubDate') or '').strip()
        news = []
        for ni in item.findall('ht:news_item', namespaces=TRENDS_NS):
            nt = (ni.findtext('ht:news_item_title', namespaces=TRENDS_NS) or '').strip()
            nu = (ni.findtext('ht:news_item_url', namespaces=TRENDS_NS) or '').strip()
            if nt:
                news.append({'title': nt, 'url': nu})
        if title:
            items.append({
                'title': title,
                'approx_traffic': traffic,
                'pub_date': pub_date,
                'news': news[:2],
            })
    return items


def fetch_youtube_autocomplete(query, timeout=6, limit=10):
    """Fetch YouTube search autocomplete phrases for natural viewer search intent."""
    q = urllib.parse.quote(str(query).strip())
    url = YT_SUGGEST_URL.format(q=q)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    suggestions = data[1] if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list) else []
    return [str(s).strip() for s in suggestions[:limit] if str(s).strip()]


def score_topic_candidates(candidates):
    """Rank topic_selection candidates by demand signal, 3D fit, competitor gap, and novelty."""
    if not isinstance(candidates, list) or len(candidates) < 3:
        raise ValueError('Provide at least 3 topic candidates to compare')
    ranked = []
    for item in candidates:
        if not isinstance(item, dict) or not str(item.get('subject', '')).strip():
            raise ValueError('Each candidate must be a dict with a non-empty subject')
        trend_ok = bool(str(item.get('trend_signal', '')).strip())
        gap_ok = bool(str(item.get('competitor_gap', '')).strip())
        hook_ok = bool(str(item.get('silent_hook', '')).strip())
        visual_score = int(item.get('visual_3d_score', 3))
        demand_score = int(item.get('demand_score', 3 if trend_ok else 1))
        total = (
            max(1, min(5, visual_score)) * 2
            + max(1, min(5, demand_score)) * 2
            + (2 if gap_ok else 0)
            + (2 if hook_ok else 0)
        )
        ranked.append({
            'subject': item['subject'].strip(),
            'score': total,
            'has_trend_signal': trend_ok,
            'has_competitor_gap': gap_ok,
            'has_silent_hook': hook_ok,
        })
    ranked.sort(key=lambda r: r['score'], reverse=True)
    return ranked


def validate_research_evidence(brief):
    """Validate optional/recommended V5 research fields (`trend_signal` and `sources`) in creative_brief."""
    if not isinstance(brief, dict):
        raise ValueError('creative_brief must be a dict')
    warnings = []
    trend = brief.get('trend_signal')
    if not isinstance(trend, dict) or not str(trend.get('query', '')).strip():
        warnings.append('missing creative_brief.trend_signal (Google Trends / YouTube search intent)')
    sources = brief.get('sources')
    if not isinstance(sources, list) or len(sources) == 0:
        warnings.append('missing creative_brief.sources (engineering/factual references)')
    else:
        for idx, src in enumerate(sources):
            if not isinstance(src, str) or len(src.strip()) < 8:
                raise ValueError(f'creative_brief.sources[{idx}] must be a non-empty reference string or URL')
    return {'ok': len(warnings) == 0, 'warnings': warnings}


def main():
    ap = argparse.ArgumentParser(description='Google Trends & YouTube search intent research')
    ap.add_argument('--geo', default='US', help='Google Trends country code (default: US)')
    ap.add_argument('--query', default='', help='Topic query for YouTube search autocomplete')
    ap.add_argument('--limit', type=int, default=15, help='Max Trends items to return')
    args = ap.parse_args()
    out = {'geo': args.geo.upper(), 'trends': [], 'youtube_suggestions': []}
    try:
        out['trends'] = fetch_google_trends_rss(geo=args.geo, limit=args.limit)
    except Exception as exc:
        out['trends_error'] = str(exc)
    if args.query.strip():
        try:
            out['youtube_suggestions'] = fetch_youtube_autocomplete(args.query)
        except Exception as exc:
            out['youtube_error'] = str(exc)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
