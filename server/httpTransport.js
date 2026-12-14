import fs from 'node:fs'
import path from 'node:path'

/** Shared transient socket/network error codes across all HTTP clients and schedulers. */
export const TRANSIENT_NETWORK_CODES = new Set([
  'UND_ERR_SOCKET',
  'ECONNREFUSED',
  'ECONNRESET',
  'ETIMEDOUT',
  'UND_ERR_CONNECT_TIMEOUT',
  'EPIPE',
  'EAI_AGAIN'
])

/** Default gentle Edge-TTS concurrency to avoid Microsoft WebSocket throttling. */
export const DEFAULT_EDGE_CONCURRENCY = 24

/**
 * Create a lightweight async concurrency gate with optional anti-burst jitter.
 * Returns a `run(fn, { signal })` wrapper that bounds simultaneous in-flight calls
 * and aborts cleanly if `signal` fires while waiting for a slot.
 */
export function createConcurrencyGate({ maxConcurrent = 3, jitterMs = 0 } = {}) {
  const limit = Math.max(1, Number(maxConcurrent) || 1)
  let active = 0
  const waiters = []

  const release = () => {
    active = Math.max(0, active - 1)
    while (waiters.length > 0 && active < limit) {
      const next = waiters.shift()
      if (!next.cancelled) {
        active += 1
        next.resolve()
        break
      }
    }
  }

  return async function runWithGate(fn, { signal } = {}) {
    if (signal?.aborted) throw signal.reason
    if (active < limit) {
      active += 1
    } else {
      await new Promise((resolve, reject) => {
        const entry = { cancelled: false, resolve: null }
        const onAbort = () => {
          entry.cancelled = true
          reject(signal.reason)
        }
        entry.resolve = () => {
          signal?.removeEventListener?.('abort', onAbort)
          resolve()
        }
        signal?.addEventListener?.('abort', onAbort, { once: true })
        waiters.push(entry)
      })
    }

    try {
      const isTestEnv = process.env.NODE_ENV === 'test' || Boolean(process.env.NODE_TEST_CONTEXT)
      if (!isTestEnv && jitterMs > 0) {
        const delay = Math.floor(Math.random() * jitterMs)
        if (delay > 0) {
          await new Promise(resolve => setTimeout(resolve, delay))
          if (signal?.aborted) throw signal.reason
        }
      }
      return await fn()
    } finally {
      release()
    }
  }
}

/**
 * Execute a fetch request with automatic retries on transient socket/transport drops
 * (e.g. UND_ERR_SOCKET, ECONNRESET, ECONNREFUSED, ETIMEDOUT).
 */
export async function fetchWithTransportRetry(
  url,
  options,
  { fetchImpl = fetch, signal, maxRetries = 2, onRetry } = {}
) {
  for (let attempt = 0; ; attempt++) {
    try {
      return await fetchImpl(url, options)
    } catch (err) {
      const code = err?.code || err?.cause?.code
      if (signal?.aborted || attempt >= maxRetries || !TRANSIENT_NETWORK_CODES.has(code)) {
        throw err
      }
      const isTestEnv = process.env.NODE_ENV === 'test' || Boolean(process.env.NODE_TEST_CONTEXT)
      const waitMs = isTestEnv ? 10 : 1200 * (attempt + 1)
      try {
        onRetry?.({ attempt: attempt + 2, waitMs, causeCode: code })
      } catch {}
      await new Promise(resolve => setTimeout(resolve, waitMs))
    }
  }
}

/**
 * Persist a lightweight diagnostic JSON summary before ephemeral outputDir cleanup
 * so failed runs remain debuggable without retaining heavy intermediate media.
 */
export function writeCrashDiagnostic({ dir: customDir, runId, projectId, error, metrics } = {}) {
  try {
    if (!runId || (!customDir && process.env.NODE_TEST_CONTEXT)) return null
    const dir = customDir || path.join(process.cwd(), 'tmp', 'crash-reports')
    fs.mkdirSync(dir, { recursive: true })
    const file = path.join(dir, `${runId}.json`)
    const payload = {
      timestampUtc: new Date().toISOString(),
      runId,
      projectId: projectId || null,
      error: {
        name: error?.name || 'Error',
        message: String(error?.message || error || 'Unknown failure').slice(0, 1000),
        code: error?.code || error?.cause?.code || null,
        httpStatus: error?.providerStatus || error?.httpStatus || null
      },
      metrics: metrics || null
    }
    fs.writeFileSync(file, JSON.stringify(payload, null, 2))
    const files = fs.readdirSync(dir)
      .filter(f => f.endsWith('.json'))
      .map(f => ({ name: f, mtime: fs.statSync(path.join(dir, f)).mtimeMs }))
      .sort((a, b) => b.mtime - a.mtime)
    for (const stale of files.slice(15)) {
      try { fs.rmSync(path.join(dir, stale.name), { force: true }) } catch {}
    }
    return file
  } catch {
    return null
  }
}
