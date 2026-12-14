import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { execFileSync, spawn } from 'node:child_process'
import { triggerAutoEco } from '../scripts/mac_eco_mode.mjs'
import { setTimeout as sleep } from 'node:timers/promises'
import { reflectAndPolishTranslation } from '../scripts/pipeline/contextual_translate.mjs'
import { normalizeCuePerformance } from '../scripts/pipeline/cuePerformanceContract.mjs'
import {
  SHORT_ZH_INTERJECTIONS,
  buildHyMt3BatchPrompt,
  buildHyMt3CompactPrompt,
  buildHyMt3SinglePrompt,
  buildMicroBatches,
  cleanSingleHyMt3Response,
  compactKhmerForSlot,
  getKhmerOverrunRatio,
  hasPolarityFlip,
  mapWithConcurrency,
  parseHyMt3BatchLines
} from './hyMt3Prompt.js'

export { buildHyMt3BatchPrompt, buildHyMt3CompactPrompt, buildHyMt3SinglePrompt, parseHyMt3BatchLines }

export const DEFAULT_HYMT3_PORT = Number(process.env.HYMT3_PORT) || 18088
export const DEFAULT_HYMT3_ORIGIN = `http://127.0.0.1:${DEFAULT_HYMT3_PORT}/v1`
export const DEFAULT_HYMT3_MODEL_PATH = process.env.HYMT3_MODEL_PATH || 'models/hy-mt3/Hy-MT3-7B-Q4_K_M.gguf'

let activeServer = null
let activeOrigin = null
let startingPromise = null
let consecutiveTimeouts = 0
let inFlightChat = 0
let idleStopTimer = null
const chatWaiters = []

function touchHyMt3IdleTimer() {
  if (idleStopTimer) {
    clearTimeout(idleStopTimer)
    idleStopTimer = null
  }
  const idleMs = Number(process.env.HYMT3_IDLE_MS ?? 300_000)
  if (!activeServer || !Number.isFinite(idleMs) || idleMs <= 0) return
  idleStopTimer = setTimeout(() => {
    if (inFlightChat === 0) stopActiveServer()
  }, idleMs)
  idleStopTimer.unref?.()
}

async function withHyMt3Slot(fn) {
  const limit = Math.max(1, Math.min(8, Number(process.env.HYMT3_PARALLEL) || 3))
  if (inFlightChat >= limit) {
    await new Promise(resolve => chatWaiters.push(resolve))
  }
  inFlightChat++
  try {
    return await fn()
  } finally {
    inFlightChat--
    touchHyMt3IdleTimer()
    const next = chatWaiters.shift()
    if (next) next()
  }
}

export function isHyMt3ModelPresent(modelPath = DEFAULT_HYMT3_MODEL_PATH) {
  try {
    return fs.existsSync(path.resolve(modelPath))
  } catch {
    return false
  }
}

export function stopHyMt3Server() {
  stopActiveServer()
}

function stopActiveServer() {
  if (idleStopTimer) {
    clearTimeout(idleStopTimer)
    idleStopTimer = null
  }
  if (!activeServer) return
  try {
    activeServer.kill('SIGTERM')
  } catch {}
  activeServer = null
  activeOrigin = null
}

process.once('exit', stopActiveServer)

export async function ensureHyMt3Server({
  modelPath = DEFAULT_HYMT3_MODEL_PATH,
  port = DEFAULT_HYMT3_PORT,
  baseUrl,
  fetchImpl = fetch,
  signal
} = {}) {
  const origin = baseUrl ? String(baseUrl).replace(/\/+$/, '') : `http://127.0.0.1:${port}/v1`
  const probe = async (timeoutMs = 400) => {
    const res = await fetchImpl(`${origin}/models`, {
      signal: AbortSignal.any([...(signal ? [signal] : []), AbortSignal.timeout(timeoutMs)])
    })
    return res.ok
  }

  try {
    if (await probe(350)) return { origin, started: false }
  } catch {}

  if (startingPromise && activeOrigin === origin) return startingPromise

  const resolvedModel = path.resolve(modelPath)
  if (!fs.existsSync(resolvedModel)) {
    throw new Error(`Offline Hy-MT3 model not found at ${modelPath}. Download Hy-MT3-7B-Q4_K_M.gguf first.`)
  }

  startingPromise = (async () => {
    try { triggerAutoEco({ reason: 'offline-hy-mt3' }) } catch {}
    const parallelSlots = Math.max(1, Math.min(8, Number(process.env.HYMT3_PARALLEL) || 3))
    const ctxSize = Math.max(4096, Number(process.env.HYMT3_CTX_SIZE) || parallelSlots * 4096)
    let perfThreads = Math.max(4, Math.min(8, Math.floor((os.cpus()?.length || 8) / 2)))
    if (process.platform === 'darwin') {
      try {
        const raw = execFileSync('sysctl', ['-n', 'hw.perflevel0.physicalcpu'], { encoding: 'utf8', timeout: 1000 }).trim()
        const n = Number(raw)
        if (Number.isInteger(n) && n >= 2 && n <= 16) perfThreads = n
      } catch {}
    }
    const proc = spawn('llama-server', [
      '-m', resolvedModel,
      '--port', String(port),
      '-ngl', '99',
      '-np', String(parallelSlots),
      '-c', String(ctxSize),
      '--threads', String(perfThreads),
      '--batch-size', '2048',
      '-fa', 'on',
      '-ctk', 'q8_0',
      '-ctv', 'q8_0',
      '--kv-unified',
      '--cont-batching',
      '--jinja'
    ], { stdio: ['ignore', 'pipe', 'pipe'] })

    activeServer = proc
    activeOrigin = origin
    let launchError
    proc.once('error', error => { launchError = error })
    proc.once('exit', () => {
      if (activeServer === proc) {
        activeServer = null
        activeOrigin = null
      }
    })

    const deadline = Date.now() + 90_000
    while (Date.now() < deadline) {
      if (signal?.aborted) {
        stopActiveServer()
        throw signal.reason
      }
      if (launchError) throw new Error('Install llama-server to start the local Hy-MT3 translation engine.', { cause: launchError })
      if (proc.exitCode !== null) throw new Error(`llama-server exited early with code ${proc.exitCode}.`)
      try {
        if (await probe(500)) return { origin, started: true }
      } catch {}
      await sleep(400)
    }
    stopActiveServer()
    throw new Error('Timed out waiting for local Hy-MT3 llama-server to start.')
  })().finally(() => {
    startingPromise = null
  })

  return startingPromise
}

async function resolveHyMt3Origin(options = {}) {
  const fetchImpl = options.fetchImpl || fetch
  let origin = options.baseUrl ? String(options.baseUrl).replace(/\/+$/, '') : DEFAULT_HYMT3_ORIGIN
  if (!options.fetchImpl && process.env.NODE_ENV !== 'test' && !process.env.NODE_TEST_CONTEXT) {
    const server = await ensureHyMt3Server({
      modelPath: options.modelPath,
      baseUrl: options.baseUrl,
      fetchImpl,
      signal: options.signal
    })
    origin = server.origin
  }
  return { origin, fetchImpl }
}

async function callHyMt3Chat(origin, fetchImpl, prompt, options = {}) {
  return withHyMt3Slot(async () => {
    const timeoutMs = options.timeoutMs || 120_000
    const signal = AbortSignal.any([...(options.signal ? [options.signal] : []), AbortSignal.timeout(timeoutMs)])
    try {
      const response = await fetchImpl(`${origin}/chat/completions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal,
        body: JSON.stringify({
          model: options.model || 'hy-mt3-7b',
          messages: [{ role: 'user', content: prompt }],
          temperature: options.temperature ?? 0.35,
          top_p: 0.6,
          top_k: 20,
          repeat_penalty: 1.05,
          max_tokens: options.maxTokens || 512,
          ...(options.responseFormat ? { response_format: options.responseFormat } : {})
        })
      })
      if (!response.ok) throw new Error(`Offline Hy-MT3 request failed (HTTP ${response.status}).`)
      consecutiveTimeouts = 0
      const body = await response.json()
      return { raw: body?.choices?.[0]?.message?.content || '', usage: body?.usage || null }
    } catch (err) {
      if (err?.name === 'TimeoutError' && !options.signal?.aborted) {
        consecutiveTimeouts++
        if (consecutiveTimeouts >= 2 && activeServer && !options.fetchImpl) {
          consecutiveTimeouts = 0
          try { activeServer.kill('SIGKILL') } catch {}
          activeServer = null
          await ensureHyMt3Server({ modelPath: options.modelPath, baseUrl: options.baseUrl, signal: options.signal }).catch(() => {})
        }
      }
      throw err
    }
  })
}

function needsKhmerRetry(text, sourceText = '') {
  return !text || !/[\u1780-\u17B3]/u.test(text) || /[\u4e00-\u9fff]/.test(text) || hasPolarityFlip(sourceText, text)
}

async function translateSingleCue(sourceText, sceneContext, options, origin, fetchImpl) {
  const cleanSrc = String(sourceText || '').trim()
  const bare = cleanSrc.replace(/[。！？!?,.\s]+/g, '')
  if (SHORT_ZH_INTERJECTIONS[bare]) return { text: SHORT_ZH_INTERJECTIONS[bare], usage: null }

  const maxTokens = options.maxTokens || Math.max(256, Math.min(2048, cleanSrc.length * 8))
  try {
    const prompt = buildHyMt3SinglePrompt(cleanSrc, sceneContext, { prevLines: options.prevLines })
    let { raw, usage } = await callHyMt3Chat(origin, fetchImpl, prompt, { ...options, maxTokens })
    let text = cleanSingleHyMt3Response(raw)
    if (needsKhmerRetry(text, cleanSrc)) {
      const preserveAffirmative = hasPolarityFlip(cleanSrc, text)
      const retryPrompt = buildHyMt3SinglePrompt(cleanSrc, sceneContext, { minimal: true, preserveAffirmative })
      const retryRes = await callHyMt3Chat(origin, fetchImpl, retryPrompt, { ...options, maxTokens, temperature: 0.1 })
      const retryText = cleanSingleHyMt3Response(retryRes.raw)
      if (/[\u1780-\u17B3]/u.test(retryText) && (!preserveAffirmative || !hasPolarityFlip(cleanSrc, retryText))) {
        text = retryText
      }
      usage = retryRes.usage || usage
    }
    return { text, usage }
  } catch (err) {
    if (options.signal?.aborted) throw err
    return { text: '', usage: null }
  }
}

async function translateMicroBatch(chunk, prevLines, sceneContext, options, origin, fetchImpl, nextLine = '') {
  const totalChars = chunk.reduce((sum, c) => sum + String(c.source || '').length, 0)
  const maxTokens = options.maxTokens || Math.max(512, Math.min(3072, totalChars * 8))
  let parsed = new Array(chunk.length).fill('')
  let usage = null
  const useJsonSchema = options.useJsonSchema ?? (process.env.NODE_ENV !== 'test' && !process.env.NODE_TEST_CONTEXT && !options.fetchImpl)
  const batchResponseFormat = useJsonSchema ? {
    type: 'json_schema',
    json_schema: {
      name: 'hy_mt3_batch',
      strict: true,
      schema: {
        type: 'object',
        properties: {
          lines: {
            type: 'array',
            items: {
              type: 'object',
              properties: { id: { type: 'string' }, khmer: { type: 'string' } },
              required: ['id', 'khmer'],
              additionalProperties: false
            }
          }
        },
        required: ['lines'],
        additionalProperties: false
      }
    }
  } : undefined
  const prompt = buildHyMt3BatchPrompt(chunk, sceneContext, { prevLines, nextLine })
  for (let attempt = 1; attempt <= 2; attempt++) {
    try {
      const responseFormat = attempt === 1 ? batchResponseFormat : undefined
      const res = await callHyMt3Chat(origin, fetchImpl, prompt, { ...options, maxTokens, responseFormat })
      usage = res.usage
      parsed = parseHyMt3BatchLines(res.raw, chunk)
      break
    } catch (err) {
      if (options.signal?.aborted || attempt >= 2) break
      await sleep(300)
    }
  }

  const out = new Array(chunk.length)
  for (let i = 0; i < chunk.length; i++) {
    const src = chunk[i].source || ''
    const bare = String(src).trim().replace(/[。！？!?,.\s]+/g, '')
    if (SHORT_ZH_INTERJECTIONS[bare]) {
      out[i] = SHORT_ZH_INTERJECTIONS[bare]
      continue
    }
    if (!needsKhmerRetry(parsed[i], src)) {
      out[i] = parsed[i]
      continue
    }
    const single = await translateSingleCue(src, sceneContext, { ...options, prevLines: i > 0 ? [chunk[i - 1].source] : prevLines }, origin, fetchImpl)
    if (single.usage) usage = single.usage
    out[i] = single.text || parsed[i] || ''
  }
  return { translations: out, usage }
}

export async function translateCuesWithHyMt3(cues, sceneContext = {}, options = {}) {
  if (!Array.isArray(cues) || cues.length === 0) return []
  const { origin, fetchImpl } = await resolveHyMt3Origin(options)
  const batchSize = Math.max(1, Math.min(12, Number(options.batchSize) || 10))
  const concurrency = Math.max(1, Math.min(4, Number(options.concurrency) || 3))
  const batches = buildMicroBatches(cues, batchSize)

  const continuityLines = (Array.isArray(sceneContext?.continuity) ? sceneContext.continuity : (Array.isArray(options?.continuity) ? options.continuity : []))
    .map(p => (typeof p === 'string' ? p : p?.source || p?.text || ''))
    .filter(Boolean)
    .slice(-3)

  const batchResults = await mapWithConcurrency(batches, concurrency, async ({ startIdx, chunk }) => {
    const prevLines = startIdx === 0
      ? continuityLines
      : cues.slice(Math.max(0, startIdx - 3), startIdx).map(p => p.source || p.text || '').filter(Boolean)
    const nextLine = cues[startIdx + chunk.length]?.source || cues[startIdx + chunk.length]?.text || ''
    const normalizedChunk = chunk.map(c => ({ id: c.id, source: c.source || c.text || '', gender: c.gender }))
    return translateMicroBatch(normalizedChunk, prevLines, sceneContext, options, origin, fetchImpl, nextLine)
  })

  const mapped = []
  batches.forEach(({ chunk }, bIdx) => {
    const { translations } = batchResults[bIdx]
    chunk.forEach((c, j) => {
      const text = translations[j] || c.khmer || ''
      const slotMs = Math.max(0, (Number(c.endMs) || 0) - (Number(c.startMs) || 0))
      const performance = normalizeCuePerformance({ pitch: 'mid', rate: 1, intensity: 3 }, c)
      mapped.push({
        ...c,
        khmer: text,
        khmer_faithful: text,
        khmer_subtitle: text,
        khmer_dub_full: text,
        khmer_dub_compact: compactKhmerForSlot(text, slotMs),
        emotion: c.emotion || 'neutral',
        intensity: performance.intensity,
        pitch: performance.pitch,
        rate: performance.rate,
        tone: c.tone || 'natural',
        cultural_note: '',
        status: 'review',
        qcStatus: 'needs_human_qc',
        proposalProvenance: { provider: 'hymt3', model: options.model || 'hy-mt3-7b', createdAt: new Date().toISOString() }
      })
    })
  })

  return reflectAndPolishTranslation(mapped, options)
}

export async function generateHyMt3LocalizationLines(segments, sceneContext = {}, options = {}) {
  if (!Array.isArray(segments) || segments.length === 0) {
    return { data: { lines: [] }, evidence: null }
  }
  const { origin, fetchImpl } = await resolveHyMt3Origin(options)
  const batchSize = Math.max(1, Math.min(12, Number(options.batchSize) || 10))
  const concurrency = Math.max(1, Math.min(4, Number(options.concurrency) || 3))
  const batches = buildMicroBatches(segments, batchSize)

  const continuityLines = (Array.isArray(sceneContext?.continuity) ? sceneContext.continuity : (Array.isArray(options?.continuity) ? options.continuity : []))
    .map(p => (typeof p === 'string' ? p : p?.source || p?.text || ''))
    .filter(Boolean)
    .slice(-3)

  const speakerMap = new Map(
    (Array.isArray(sceneContext?.characters) ? sceneContext.characters : [])
      .map(ch => [ch.id, ch])
  )

  const batchResults = await mapWithConcurrency(batches, concurrency, async ({ startIdx, chunk }) => {
    const prevLines = startIdx === 0
      ? continuityLines
      : segments.slice(Math.max(0, startIdx - 3), startIdx).map(p => p.source || p.text || '').filter(Boolean)
    const nextLine = segments[startIdx + chunk.length]?.source || segments[startIdx + chunk.length]?.text || ''
    const normalizedChunk = chunk.map(s => {
      const sp = speakerMap.get(s.speakerId)
      return {
        id: s.id,
        source: s.source || s.text || '',
        gender: s.gender || sp?.acousticGender || sp?.gender,
        role: sp?.identityNotes || sp?.khmerName || sp?.name || ''
      }
    })
    return translateMicroBatch(normalizedChunk, prevLines, sceneContext, options, origin, fetchImpl, nextLine)
  })

  const lines = []
  let lastUsage = null
  batches.forEach(({ chunk }, bIdx) => {
    const { translations, usage } = batchResults[bIdx]
    if (usage) lastUsage = usage
    chunk.forEach((seg, j) => {
      const text = translations[j] || ''
      const slotMs = Math.max(0, (Number(seg.endMs) || 0) - (Number(seg.startMs) || 0))
      lines.push({
        segmentId: seg.id,
        khmer_faithful: text,
        khmer_subtitle: text,
        khmer_dub_full: text,
        khmer_dub_compact: compactKhmerForSlot(text, slotMs),
        _slotMs: slotMs,
        emotion: seg.emotion || 'neutral',
        meaningWarnings: []
      })
    })
  })

  const compactThreshold = options.compactThreshold ?? 1.35
  const skipCompactPass = options.skipCompactPass ?? true
  const severeOverrun = !skipCompactPass
    ? lines.filter(l => l._slotMs > 0 && getKhmerOverrunRatio(l.khmer_dub_compact, l._slotMs) > compactThreshold)
    : []
  if (severeOverrun.length > 0) {
    await mapWithConcurrency(buildMicroBatches(severeOverrun, batchSize), concurrency, async ({ chunk }) => {
      try {
        const prompt = buildHyMt3CompactPrompt(chunk.map(l => ({ id: l.segmentId, khmer: l.khmer_dub_compact, targetMs: l._slotMs })))
        const res = await callHyMt3Chat(origin, fetchImpl, prompt, { ...options, maxTokens: 1024 })
        const compressed = parseHyMt3BatchLines(res.raw, chunk.map(l => ({ id: l.segmentId })))
        chunk.forEach((line, idx) => {
          const next = compressed[idx]
          if (next && !needsKhmerRetry(next) && next.length < line.khmer_dub_compact.length) line.khmer_dub_compact = next
        })
      } catch {}
    })
  }
  for (const l of lines) delete l._slotMs

  return { data: { lines }, evidence: { provider: 'hymt3', model: options.model || 'hy-mt3-7b', usage: lastUsage } }
}
