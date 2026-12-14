"""Lightweight Round-Robin proxy pool with health probing and circuit-breaker cooldowns for Edge-TTS."""
import os
import shutil
import socket
import subprocess
import time
from pathlib import Path

_PROBE_CACHE = {'ts': 0.0, 'ok': False}
_PROBE_TTL_S = 60.0
_AUTO_START_ATTEMPTED = False


def _probe_http_proxy(host='127.0.0.1', port=8443, timeout=1.5):
    """Verify the local proxy can actually tunnel HTTPS traffic, not just accept TCP."""
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            sock.settimeout(timeout)
            sock.sendall(
                b'CONNECT api.msedgeservices.com:443 HTTP/1.1\r\n'
                b'Host: api.msedgeservices.com:443\r\n\r\n'
            )
            banner = sock.recv(64)
            return b' 200 ' in banner or banner.startswith(b'HTTP/1.1 200') or banner.startswith(b'HTTP/1.0 200')
    except OSError:
        return False


def _ensure_local_glider_started(host='127.0.0.1', port=8443):
    """Auto-start wireproxy nodes + glider on 127.0.0.1:8443 when configured on disk."""
    global _AUTO_START_ATTEMPTED
    if _AUTO_START_ATTEMPTED or os.environ.get('SAMLENG_AUTO_WARP') == '0' or os.environ.get('NODE_TEST_CONTEXT'):
        return False
    _AUTO_START_ATTEMPTED = True
    pool_dir = Path.home() / '.samleng-runtime' / 'warp-pool'
    conf = pool_dir / 'glider.conf'
    if not conf.exists():
        return False
    glider_bin = shutil.which('glider') or '/opt/homebrew/bin/glider'
    wireproxy_bin = shutil.which('wireproxy') or '/opt/homebrew/bin/wireproxy'
    if not os.path.exists(glider_bin) or not os.path.exists(wireproxy_bin):
        return False
    max_nodes = int(os.environ.get('WARP_MAX_ACTIVE_NODES', '6') or 0)
    node_dirs = sorted(pool_dir.glob('node_*'))
    if max_nodes > 0:
        node_dirs = node_dirs[:max_nodes]
    for node_dir in node_dirs:
        wp_conf = node_dir / 'wireproxy.conf'
        if wp_conf.exists():
            with open(node_dir / 'wireproxy.log', 'ab') as log_f:
                subprocess.Popen(
                    [wireproxy_bin, '-c', str(wp_conf)],
                    stdout=log_f,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                    close_fds=False,
                )
    with open(pool_dir / 'glider.log', 'ab') as glider_log:
        subprocess.Popen(
            [glider_bin, '-config', str(conf)],
            stdout=glider_log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            close_fds=False,
        )
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline:
        if _probe_http_proxy(host, port, timeout=1.0):
            return True
        time.sleep(0.15)
    return _probe_http_proxy(host, port, timeout=1.5)


def stop_warp_proxy_pool():
    """Stop local wireproxy nodes and glider started for ~/.samleng-runtime/warp-pool."""
    global _AUTO_START_ATTEMPTED
    if os.name == 'nt':
        for exe in ('wireproxy.exe', 'glider.exe'):
            subprocess.run(['taskkill', '/F', '/IM', exe], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        pool_marker = str(Path.home() / '.samleng-runtime' / 'warp-pool')
        for pattern in (f'wireproxy.*{pool_marker}', f'glider.*{pool_marker}'):
            subprocess.run(['pkill', '-TERM', '-f', pattern], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    _PROBE_CACHE['ts'] = 0.0
    _PROBE_CACHE['ok'] = False
    _AUTO_START_ATTEMPTED = False
    return True


def _is_local_glider_active(host='127.0.0.1', port=8443, clock=time.monotonic):
    conf = Path.home() / '.samleng-runtime' / 'warp-pool' / 'glider.conf'
    if not conf.exists():
        return False
    now = clock()
    if (now - _PROBE_CACHE['ts']) < _PROBE_TTL_S and _PROBE_CACHE['ts'] > 0.0:
        return _PROBE_CACHE['ok']
    ok = _probe_http_proxy(host, port, timeout=1.5)
    if not ok:
        ok = _ensure_local_glider_started(host, port)
    _PROBE_CACHE['ts'] = time.monotonic()
    _PROBE_CACHE['ok'] = ok
    return ok


def parse_proxy_list(raw=None):
    """Parse comma/newline-separated proxy URLs, or auto-detect/auto-start local glider WARP pool."""
    if raw is None:
        raw = os.environ.get('EDGE_TTS_PROXIES')
    if raw is None:
        if _is_local_glider_active():
            default_proxy = 'http://127.0.0.1:8443'
            os.environ.setdefault('EDGE_TTS_PROXIES', default_proxy)
            return [default_proxy]
        return []
    return [p.strip() for p in str(raw).replace('\n', ',').split(',') if p.strip()]


class EdgeProxyPool:
    """Round-robin proxy selector with exponential circuit-breaker cooldowns."""

    def __init__(self, proxies=None, cooldown_s=60.0, max_cooldown_s=600.0, clock=time.monotonic):
        self._proxies = list(proxies if proxies is not None else parse_proxy_list())
        self._cooldown_s = float(cooldown_s)
        self._max_cooldown_s = max(float(cooldown_s), float(max_cooldown_s))
        self._clock = clock
        self._cursor = 0
        self._cooldown_until = {}
        self._strikes = {}

    @property
    def enabled(self):
        return len(self._proxies) > 0

    def __len__(self):
        return len(self._proxies)

    def pick_proxy(self):
        """Return next healthy proxy URL, or None if pool is empty/all cooling down."""
        if not self._proxies:
            return None
        now = self._clock()
        total = len(self._proxies)
        for offset in range(total):
            idx = (self._cursor + offset) % total
            candidate = self._proxies[idx]
            if self._cooldown_until.get(candidate, 0.0) <= now:
                self._cursor = (idx + 1) % total
                return candidate
        # If every proxy is cooling down, fall back to direct connection (None)
        return None

    def mark_failed(self, proxy, cooldown_s=None):
        """Temporarily sideline a failing proxy with exponential circuit-breaker backoff."""
        if not proxy:
            return
        strikes = self._strikes.get(proxy, 0) + 1
        self._strikes[proxy] = strikes
        base = self._cooldown_s if cooldown_s is None else float(cooldown_s)
        duration = min(self._max_cooldown_s, max(1.0, base) * (2 ** (strikes - 1)))
        self._cooldown_until[proxy] = self._clock() + duration

    def mark_ok(self, proxy):
        """Clear cooldown and consecutive failure strikes on a proxy that succeeded."""
        if proxy:
            self._cooldown_until.pop(proxy, None)
            self._strikes.pop(proxy, None)


_SHARED_POOL = None


def get_edge_proxy_pool():
    """Return process-wide shared EdgeProxyPool so all providers share circuit-breaker state."""
    global _SHARED_POOL
    if _SHARED_POOL is None:
        _SHARED_POOL = EdgeProxyPool()
    return _SHARED_POOL
