"""Async client and auto-launcher for the Edge-TTS Go sidecar binary."""
import atexit
import os
import subprocess
import time
import urllib.request
import weakref
from pathlib import Path

_GO_URL = os.environ.get('EDGE_TTS_GO_URL', 'http://127.0.0.1:18766').rstrip('/')
_GO_BIN = Path(__file__).resolve().parents[2] / 'server' / 'go-edge-tts' / 'edge-tts-sidecar'
_SIDECAR_PROC = None
_LAST_CHECK = {'ts': 0.0, 'ok': False}
_LOOP_SESSIONS = weakref.WeakKeyDictionary()


def _health_ok(timeout=0.4):
    try:
        with urllib.request.urlopen(f'{_GO_URL}/health', timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def ensure_go_sidecar():
    """Return True if the Go sidecar is reachable (auto-starting it once if built)."""
    global _SIDECAR_PROC
    if os.environ.get('SAMLENG_EDGE_GO') == '0':
        return False
    now = time.monotonic()
    if (now - _LAST_CHECK['ts']) < 30.0 and _LAST_CHECK['ok']:
        return True
    if _health_ok():
        _LAST_CHECK.update({'ts': now, 'ok': True})
        return True
    if not _GO_BIN.exists():
        _LAST_CHECK.update({'ts': now, 'ok': False})
        return False
    if _SIDECAR_PROC is None or _SIDECAR_PROC.poll() is not None:
        addr = _GO_URL.replace('http://', '').replace('https://', '')
        _SIDECAR_PROC = subprocess.Popen(
            [str(_GO_BIN), '-addr', addr],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        atexit.register(lambda: _SIDECAR_PROC.terminate() if _SIDECAR_PROC and _SIDECAR_PROC.poll() is None else None)
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            if _health_ok(timeout=0.25):
                _LAST_CHECK.update({'ts': time.monotonic(), 'ok': True})
                return True
            time.sleep(0.05)
    ok = _health_ok()
    _LAST_CHECK.update({'ts': time.monotonic(), 'ok': ok})
    return ok


async def synthesize_via_go(text, output, voice, rate, pitch, volume, boundary='WordBoundary', proxy=None):
    """Synthesize via the Go sidecar HTTP endpoint; returns list of wordBoundaries or None."""
    if not ensure_go_sidecar():
        return None
    import asyncio
    import aiohttp
    try:
        from edge_tts import constants, drm
    except ImportError:
        return None

    loop = asyncio.get_running_loop()
    session = _LOOP_SESSIONS.get(loop)
    if session is None or session.closed:
        session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=35))
        _LOOP_SESSIONS[loop] = session

    payload = {
        'text': text,
        'voice': voice,
        'rate': rate,
        'pitch': pitch,
        'volume': volume,
        'output': os.path.abspath(output),
        'boundary': boundary,
        'secMsGec': drm.DRM.generate_sec_ms_gec(),
        'secMsGecVersion': getattr(constants, 'SEC_MS_GEC_VERSION', '2-143.0.3650.75'),
        'muid': drm.DRM.generate_muid(),
        'proxy': proxy or '',
    }
    async with session.post(f'{_GO_URL}/synthesize', json=payload) as resp:
        data = await resp.json()
        if resp.status != 200 or not data.get('ok'):
            raise RuntimeError(data.get('error') or f'go sidecar status {resp.status}')
        boundaries = []
        for wb in data.get('wordBoundaries') or []:
            if boundary == 'WordBoundary':
                start_ms = round(float(wb.get('offsetMs', 0)))
                end_ms = round(float(wb.get('offsetMs', 0)) + float(wb.get('durationMs', 0)))
                boundaries.append({'text': wb.get('text', ''), 'startMs': start_ms, 'endMs': end_ms})
        return boundaries


async def synthesize_batch_via_go(items, concurrency=24):
    """Batch-synthesize multiple cues in one Go sidecar HTTP request."""
    if not items:
        return []
    if not ensure_go_sidecar():
        return None
    import asyncio
    import aiohttp
    from edge_tts import constants, drm

    loop = asyncio.get_running_loop()
    session = _LOOP_SESSIONS.get(loop)
    if session is None or session.closed:
        session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120))
        _LOOP_SESSIONS[loop] = session

    sec_ver = getattr(constants, 'SEC_MS_GEC_VERSION', '2-143.0.3650.75')
    payload_items = [
        {
            'text': item['text'],
            'voice': item['voice'],
            'rate': item.get('rate', '+0%'),
            'pitch': item.get('pitch', '+0Hz'),
            'volume': item.get('volume', '+0%'),
            'output': os.path.abspath(item['output']),
            'boundary': item.get('boundary', 'WordBoundary'),
            'secMsGec': drm.DRM.generate_sec_ms_gec(),
            'secMsGecVersion': sec_ver,
            'muid': drm.DRM.generate_muid(),
            'proxy': item.get('proxy') or '',
        }
        for item in items
    ]
    async with session.post(
        f'{_GO_URL}/synthesize-batch',
        json={'items': payload_items, 'concurrency': concurrency},
    ) as resp:
        data = await resp.json()
        if resp.status != 200 or not data.get('ok'):
            raise RuntimeError(data.get('error') or f'go sidecar batch status {resp.status}')
        return data.get('results') or []
