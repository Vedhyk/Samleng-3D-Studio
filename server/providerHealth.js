// Process-wide provider health: a circuit breaker per (provider, key, model).
//
// retryTransient() in pipelineScheduler.js recovers from a failure inside one
// call, and generateText() already rotates keys and models inside one call. Both
// forget everything the moment the call returns. A 217-minute drama needs ~110
// localization calls: without shared state, a key that is out of credit or a
// model that keeps returning 429 is rediscovered on every one of them.
//
// This module keeps that knowledge. It follows the shape of ARTEX's llmpool
// registry: deterministic failures (401 / 402 / 403 / 404) open the breaker on the
// first occurrence, transient ones (429, 5xx, transport) after a small number of
// consecutive failures, and the cooling-off window lengthens with each trip. The
// state is written to disk so a restart does not re-probe a dead backend.
//
// Rules mirrored from ARTEX:
//  - The registry outlives any single call, so rebuilding provider settings
//    never clears what has been learned about a broken backend.
//  - A success clears the state for that identity.
//  - A cooling-off is advisory, never a hard gate: when every candidate is open,
//    the caller probes anyway, because stalling a pipeline is worse than one
//    extra failed request. See rankCandidates().

import fs from 'node:fs'
import path from 'node:path'
import { createHash } from 'node:crypto'

export const DEFAULT_SOFT_TRIP_AFTER = 3
// First trip cools for a minute, the second for five, everything after for half
// an hour. A rate-limited key recovers quickly; one that keeps failing stops
// being probed every round.
export const DEFAULT_COOLDOWN_LADDER = [60_000, 5 * 60_000, 30 * 60_000]
const HARD_STATUSES = new Set([401, 402, 403, 404])
const TRANSIENT_NETWORK_CODES = new Set(['ECONNRESET', 'ETIMEDOUT', 'EAI_AGAIN', 'ENOTFOUND', 'EPIPE', 'UND_ERR_CONNECT_TIMEOUT', 'UND_ERR_SOCKET'])
const MAX_ENTRIES = 200
const MAX_ERROR_LENGTH = 300
const STALE_MS = 24 * 60 * 60 * 1000

/** Deterministic failures trip the breaker immediately; they need a human to fix. */
export function isHardProviderFailure(status) {
  return HARD_STATUSES.has(Number(status))
}

/** Transient failures are worth retrying, but a run of them means the backend is down. */
export function isTransientProviderFailure(status, code) {
  const n = Number(status)
  if (n === 0 || Number.isNaN(n)) return TRANSIENT_NETWORK_CODES.has(String(code || '')) || n === 0
  return n === 408 || n === 425 || n === 429 || n >= 500
}

/**
 * Identity of one attemptable profile. Key ids are hashed, never stored: the
 * registry is written to disk and must not become a credential leak.
 */
export function providerHealthId({ provider = 'gemini', apiKey, keyId, model = '' } = {}) {
  const secret = typeof apiKey === 'string' && apiKey ? apiKey : String(keyId || 'none')
  const digest = createHash('sha256').update(`${provider}\u0000${secret}`).digest('hex').slice(0, 16)
  return `${provider}:${digest}:${model || 'default'}`
}

function trimError(error) {
  const text = String(error?.message || error || 'provider failure').replace(/\s+/g, ' ').trim()
  return text.length > MAX_ERROR_LENGTH ? `${text.slice(0, MAX_ERROR_LENGTH)}…` : text
}

function defaultFile(env = process.env) {
  const configured = env.SAMLENG_PROVIDER_HEALTH_FILE
  if (typeof configured === 'string') {
    const value = configured.trim()
    if (!value || value === 'memory' || value === 'off') return null
    return value
  }
  // The Node test runner sets NODE_TEST_CONTEXT in its child processes. Tests must
  // never inherit or leave behind a breaker state from another file.
  if (env.NODE_TEST_CONTEXT) return null
  return path.join(process.cwd(), '.samleng-runtime', 'provider-health.json')
}

export class ProviderHealthRegistry {
  constructor({ file = null, now = Date.now, softTripAfter = DEFAULT_SOFT_TRIP_AFTER, cooldownLadder = DEFAULT_COOLDOWN_LADDER } = {}) {
    this.file = file
    this.now = now
    this.softTripAfter = softTripAfter > 0 ? softTripAfter : DEFAULT_SOFT_TRIP_AFTER
    this.cooldownLadder = Array.isArray(cooldownLadder) && cooldownLadder.length ? cooldownLadder : DEFAULT_COOLDOWN_LADDER
    this.states = new Map()
    this.#load()
  }

  /** Read-only copy of one identity's state, or null when nothing is known. */
  state(id) {
    const state = this.states.get(id)
    return state ? { ...state } : null
  }

  /** True while the identity is inside a cooling-off window. */
  isOpen(id) {
    const state = this.states.get(id)
    return Boolean(state && this.now() < state.openUntil)
  }

  /** Milliseconds until the window closes (0 when closed). */
  cooldownRemaining(id) {
    const state = this.states.get(id)
    if (!state) return 0
    return Math.max(0, state.openUntil - this.now())
  }

  /**
   * A completed call is evidence the backend works. Clears the whole entry so a
   * recovered profile starts from a clean slate rather than inheriting an old
   * trip count that would make its next stumble immediately fatal.
   */
  recordSuccess(id) {
    if (!this.states.has(id)) return { cleared: false, tripped: false }
    this.states.delete(id)
    this.#persist()
    return { cleared: true, tripped: false }
  }

  /**
   * Record one failed attempt. Returns { tripped, message } so the caller can log
   * why a profile was taken out of rotation.
   */
  recordFailure(id, error, { softTripAfter, maxCooldownMs } = {}) {
    const status = Number(error?.providerStatus ?? error?.httpStatus ?? 0) || 0
    const code = error?.cause?.code || error?.code || null
    const hard = isHardProviderFailure(status)
    const at = this.now()
    const cap = Number.isFinite(maxCooldownMs) && maxCooldownMs > 0 ? maxCooldownMs : Infinity
    const previous = this.states.get(id) || { fails: 0, trips: 0, openUntil: 0, lastError: '', lastAt: 0 }
    const next = { ...previous, lastError: trimError(error), lastAt: at }

    if (hard) {
      next.fails = 0
      next.trips = previous.trips + 1
      const baseCooldown = this.#cooldownFor(next.trips)
      const rawCooldown = status === 404 ? Math.max(6 * 60 * 60_000, baseCooldown) : baseCooldown
      next.openUntil = at + Math.min(cap, rawCooldown)
      this.states.set(id, next)
      this.#persist()
      return { tripped: true, hard: true, status, message: `HTTP ${status || 'error'} is deterministic: ${next.lastError}` }
    }

    // Anything that is neither hard nor transient (a 400 from a malformed or
    // over-long request) is not evidence about the backend: record the message,
    // count nothing, stay closed.
    if (!isTransientProviderFailure(status, code)) {
      this.states.set(id, { ...previous, lastError: next.lastError, lastAt: at })
      this.#persist()
      return { tripped: false, hard: false, status, message: null }
    }

    next.fails = previous.fails + 1
    const tripThreshold = softTripAfter > 0 ? softTripAfter : this.softTripAfter
    if (next.fails < tripThreshold) {
      this.states.set(id, next)
      this.#persist()
      return { tripped: false, hard: false, status, message: null }
    }

    next.fails = 0
    next.trips = previous.trips + 1
    next.openUntil = at + Math.min(cap, this.#cooldownFor(next.trips))
    this.states.set(id, next)
    this.#persist()
    return { tripped: true, hard: false, status, message: `${this.softTripAfter} consecutive transient failures: ${next.lastError}` }
  }

  /** Open entries only, for diagnostics and the settings UI. */
  snapshot() {
    const now = this.now()
    return [...this.states.entries()]
      .map(([id, state]) => ({ id, ...state, open: now < state.openUntil, cooldownRemainingMs: Math.max(0, state.openUntil - now) }))
      .sort((a, b) => b.lastAt - a.lastAt)
  }

  reset(id) {
    if (id === undefined) {
      const had = this.states.size > 0
      this.states.clear()
      if (had) this.#persist()
      return
    }
    if (this.states.delete(id)) this.#persist()
  }

  /**
   * Order candidates by health without ever returning an empty list: closed ones
   * first in their original order, then open ones (they are probed rather than
   * dropped, matching ARTEX's "stalling is worse than one more failed request").
   */
  rankCandidates(candidates, idOf) {
    const closed = []
    const open = []
    for (const candidate of candidates) (this.isOpen(idOf(candidate)) ? open : closed).push(candidate)
    return open.length ? [...closed, ...open] : closed
  }

  #cooldownFor(trips) {
    const ladder = this.cooldownLadder
    return ladder[Math.min(Math.max(trips, 1) - 1, ladder.length - 1)]
  }

  #load() {
    if (!this.file) return
    let parsed
    try {
      parsed = JSON.parse(fs.readFileSync(this.file, 'utf8'))
    } catch {
      return
    }
    const entries = parsed?.entries
    if (!entries || typeof entries !== 'object') return
    const now = this.now()
    for (const [id, state] of Object.entries(entries)) {
      if (!state || typeof state !== 'object') continue
      if (!/^[a-z0-9]+:[a-f0-9]{16}:[^:]+$/i.test(id)) continue
      const openUntil = Number(state.openUntil) || 0
      const lastAt = Number(state.lastAt) || 0
      // Drop expired entries, and anything old enough that it is no longer
      // evidence about the present backend.
      if (openUntil <= now || now - lastAt > STALE_MS) continue
      this.states.set(id, {
        fails: Math.max(0, Number(state.fails) || 0),
        trips: Math.max(0, Number(state.trips) || 0),
        openUntil,
        lastError: typeof state.lastError === 'string' ? state.lastError.slice(0, MAX_ERROR_LENGTH) : '',
        lastAt
      })
    }
    this.#prune()
  }

  #prune() {
    if (this.states.size <= MAX_ENTRIES) return
    const ordered = [...this.states.entries()].sort((a, b) => (b[1].lastAt || 0) - (a[1].lastAt || 0))
    this.states = new Map(ordered.slice(0, MAX_ENTRIES))
  }

  #persist() {
    if (!this.file) return
    try {
      this.#prune()
      const entries = {}
      for (const [id, state] of this.states) entries[id] = state
      const body = JSON.stringify({ version: 1, updatedAt: new Date(this.now()).toISOString(), entries })
      fs.mkdirSync(path.dirname(this.file), { recursive: true })
      const temporary = `${this.file}.${process.pid}.${Date.now()}.tmp`
      fs.writeFileSync(temporary, body, { mode: 0o600 })
      fs.renameSync(temporary, this.file)
    } catch {
      // Persistence is an optimisation for the next process, never a reason to
      // fail a provider call. In-memory state stays authoritative.
    }
  }
}

export const providerHealth = new ProviderHealthRegistry({ file: defaultFile() })
