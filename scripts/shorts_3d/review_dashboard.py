"""Self-contained HTML review dashboard for Samleng 3D Studio kits.

Inspired by kajisho5/ffmpeg-skill (_review.py / _review.html): renders a
zero-dependency local review page with 9:16 platform safe-zone overlays,
measured audio/motion gates, clickable caption/event timeline, and QA sheets.
"""
import csv
import html
import json
from pathlib import Path

from platform_safe_zones import (
    PLATFORM_SAFE_MARGINS,
    check_caption_dwell,
    check_point_safe,
    detect_static_holds,
)

_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>__TITLE__ - Samleng 3D Review</title>
<style>
:root{--bg:#0d0f12;--panel:#15181e;--border:#262b35;--text:#edf0f5;--muted:#939cad;--accent:#4f8cff;--ok:#2ecc71;--fail:#ff5c5c;--warn:#f5a623}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:var(--bg);color:var(--text);line-height:1.4}
header{padding:14px 20px;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
header h1{margin:0;font-size:16px;font-weight:600}
main{display:grid;grid-template-columns:360px 1fr;gap:18px;padding:18px;max-width:1440px;margin:0 auto}
@media(max-width:900px){main{grid-template-columns:1fr}}
.card{background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:14px}
.player-wrap{position:relative;width:100%;aspect-ratio:9/16;background:#000;border-radius:8px;overflow:hidden}
video{width:100%;height:100%;display:block;object-fit:contain}
.safe-overlay{position:absolute;inset:0;pointer-events:none;display:none}
.safe-band{position:absolute;background:rgba(255,92,92,.24);border:1px dashed rgba(255,92,92,.7)}
.controls{display:flex;gap:8px;align-items:center;margin-top:10px;flex-wrap:wrap}
button{background:#1f242d;color:var(--text);border:1px solid var(--border);border-radius:6px;padding:6px 10px;font-size:12px;cursor:pointer}
button.active{border-color:var(--accent);color:var(--accent)}
.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin-bottom:14px}
.metric{background:#101318;border:1px solid var(--border);border-radius:8px;padding:10px}
.metric .k{font-size:11px;color:var(--muted);text-transform:uppercase}
.metric .v{font-size:15px;font-weight:600;margin-top:2px}
.ok{color:var(--ok)}.fail{color:var(--fail)}.warn{color:var(--warn)}
.timeline{display:flex;flex-direction:column;gap:6px;max-height:280px;overflow:auto}
.cue{display:flex;justify-content:space-between;gap:10px;padding:7px 10px;background:#101318;border:1px solid var(--border);border-radius:6px;cursor:pointer;font-size:12px;text-align:left}
.cue:hover{border-color:var(--accent)}
.sheets{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin-top:14px}
.sheets img{width:100%;border-radius:8px;border:1px solid var(--border);display:block}
h2{font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);margin:0 0 10px}
</style>
</head>
<body>
<header>
  <h1>__TITLE__</h1>
  <span id="status-badge"></span>
</header>
<main>
  <section class="card">
    <h2>Preview &amp; Safe-Zone Overlay</h2>
    <div class="player-wrap">
      <video id="vid" controls preload="metadata" src="__VIDEO_SRC__"></video>
      <div id="safe" class="safe-overlay">
        <div id="sb-top" class="safe-band"></div>
        <div id="sb-bottom" class="safe-band"></div>
        <div id="sb-left" class="safe-band"></div>
        <div id="sb-right" class="safe-band"></div>
      </div>
    </div>
    <div class="controls" id="zone-btns">
      <button data-zone="off" class="active">Safe Zone: Off</button>
      <button data-zone="vertical_union">All 9:16</button>
      <button data-zone="youtube_shorts">Shorts</button>
      <button data-zone="tiktok">TikTok</button>
      <button data-zone="reels">Reels</button>
    </div>
  </section>
  <section>
    <div class="card">
      <h2>Measured Gates</h2>
      <div class="metrics" id="metrics"></div>
      <div id="issues"></div>
    </div>
    <div class="card" style="margin-top:14px">
      <h2>Timeline (Events &amp; Captions)</h2>
      <div class="timeline" id="timeline"></div>
    </div>
    <div class="card" style="margin-top:14px">
      <h2>Contact Sheets &amp; Cover</h2>
      <div class="sheets" id="sheets"></div>
    </div>
  </section>
</main>
<script>
const DATA = __PAYLOAD__;
const vid = document.getElementById('vid');
const safe = document.getElementById('safe');

function renderSafe(zone) {
  if (zone === 'off' || !DATA.safeMargins[zone]) { safe.style.display = 'none'; return; }
  const m = DATA.safeMargins[zone];
  safe.style.display = 'block';
  const s = (id, css) => Object.assign(document.getElementById(id).style, css);
  s('sb-top', {top:0, left:0, right:0, height:(m.top*100)+'%'});
  s('sb-bottom', {bottom:0, left:0, right:0, height:(m.bottom*100)+'%'});
  s('sb-left', {top:(m.top*100)+'%', bottom:(m.bottom*100)+'%', left:0, width:(m.left*100)+'%'});
  s('sb-right', {top:(m.top*100)+'%', bottom:(m.bottom*100)+'%', right:0, width:(m.right*100)+'%'});
}
document.getElementById('zone-btns').addEventListener('click', (e) => {
  const btn = e.target.closest('button[data-zone]');
  if (!btn) return;
  document.querySelectorAll('#zone-btns button').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  renderSafe(btn.dataset.zone);
});

const a = DATA.audit || {};
const cards = [
  ['Duration', (a.duration || 0).toFixed(2) + 's'],
  ['Loudness', (a.i ?? '-') + ' LUFS'],
  ['True Peak', (a.tp ?? '-') + ' dBTP'],
  ['Peak CPS', a.peakCPS ?? '-'],
  ['Static Holds', DATA.staticHolds.length],
  ['Unsafe Notes', DATA.safeViolations.length],
  ['Fast Captions', DATA.fastCaptions.length],
];
document.getElementById('metrics').innerHTML = cards.map(([k, v]) =>
  `<div class="metric"><div class="k">${k}</div><div class="v">${v}</div></div>`
).join('');

const tl = document.getElementById('timeline');
const items = [
  ...Object.entries(DATA.events || {}).map(([name, frame]) => ({t:(frame-1)/30, label:`[EVENT] ${name} (F${frame})`})),
  ...(DATA.cards || []).map(c => ({t:(c.first-1)/30, label:`${c.text} (${((c.last-c.first+1)/30).toFixed(2)}s)`}))
].sort((x, y) => x.t - y.t);
tl.innerHTML = items.map(it =>
  `<button class="cue" onclick="vid.currentTime=${it.t.toFixed(3)};vid.play()"><span>${it.label}</span><span>${it.t.toFixed(2)}s</span></button>`
).join('');

document.getElementById('sheets').innerHTML = DATA.images.map(src => `<img src="${src}" alt="${src}">`).join('');
const badge = document.getElementById('status-badge');
const ok = DATA.staticHolds.length === 0 && DATA.safeViolations.length === 0 && DATA.fastCaptions.length === 0;
badge.innerHTML = ok ? '<span class="ok">GATES CLEAN</span>' : '<span class="warn">CHECK WARNINGS</span>';
</script>
</body>
</html>
"""


def _read_json(path):
    return json.loads(path.read_text()) if path.is_file() else {}


def build_review_dashboard(kit_dir, video_rel_path):
    """Write self-contained review.html inside kit_dir and return its Path."""
    kit = Path(kit_dir)
    audit = _read_json(kit / 'audit.json')
    timings = _read_json(kit / 'timings.json')
    frames_csv = kit / 'frames.csv'

    static_holds = []
    if frames_csv.is_file():
        with frames_csv.open(newline='') as handle:
            deltas = [float(row['core_change']) for row in csv.DictReader(handle)]
        static_holds = detect_static_holds(deltas)

    cards = timings.get('cards', [])
    fast_captions = check_caption_dwell(cards)
    events = timings.get('events', {})
    notes = timings.get('production', {}).get('notes', [])
    safe_violations = [
        {'label': label, 'x': x, 'y': y, 'edges': edges}
        for _a, _b, x, y, label, _c in notes
        for edges in [check_point_safe(x, y)]
        if edges
    ]

    images = [p.name for p in sorted(kit.glob('check-*.jpg'))]
    if (kit / 'thumbnail.jpg').is_file():
        images.insert(0, 'thumbnail.jpg')

    payload = {
        'audit': audit,
        'events': events,
        'cards': cards,
        'staticHolds': static_holds,
        'fastCaptions': fast_captions,
        'safeViolations': safe_violations,
        'safeMargins': PLATFORM_SAFE_MARGINS,
        'images': images,
    }
    title = timings.get('production', {}).get('title') or kit.name
    rendered = (
        _TEMPLATE.replace('__TITLE__', html.escape(str(title)))
        .replace('__VIDEO_SRC__', html.escape(str(video_rel_path)))
        .replace('__PAYLOAD__', json.dumps(payload))
    )
    out_path = kit / 'review.html'
    out_path.write_text(rendered, encoding='utf-8')
    return out_path
