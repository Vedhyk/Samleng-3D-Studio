// Text-only protocol adapter. Credentials are server-side snapshots, never evidence.
import { Agent } from 'undici'
import { providerHealth, providerHealthId } from './providerHealth.js'
import { TRANSIENT_NETWORK_CODES, createConcurrencyGate } from './httpTransport.js'
import {
  GEMINI_WEB_BASE_URL,
  GEMINI_WEB_API_KEY,
  isGeminiWebAlive,
  isGeminiWebInstalled,
  startGeminiWebProcess,
  hasGeminiWebCookies,
  stripGeminiWebUiTags
} from './features/nine-router/geminiWebService.js'
export const CODECRAFT_ORIGIN = 'https://codecraftapi.com/v1'
export const NINEROUTER_PORT = String(process.env.S3D_NINEROUTER_PORT || process.env.NINEROUTER_PORT || '20129')
export const NINEROUTER_ORIGIN = `http://127.0.0.1:${NINEROUTER_PORT}/v1`
export const DEFAULT_LITELLM_ORIGIN = 'http://127.0.0.1:4000/v1'
export const DEFAULT_CLIPROXY_ORIGIN = 'http://127.0.0.1:8317/v1'
export const DEFAULT_HYMT3_ORIGIN = 'http://127.0.0.1:18088/v1'
export const DEFAULT_COLIBRI_ORIGIN = 'http://127.0.0.1:8000/v1'

export function normalizeOpenAiOrigin(rawUrl, fallback = DEFAULT_LITELLM_ORIGIN) {
  const clean = String(rawUrl || fallback).trim().replace(/\/+$/, '')
  if (!clean) return fallback
  return /\/v\d+(?:\/|$)/.test(clean) ? clean : `${clean}/v1`
}
const nineRouterConcurrency = Math.max(1, Math.min(4, Number(process.env.SAMLENG_NINEROUTER_CONCURRENCY) || 3))
const nineRouterGate = createConcurrencyGate({ maxConcurrent: nineRouterConcurrency, jitterMs: 350 })
const nineRouterDispatcher = new Agent({
  connect: { timeout: 10_000 },
  headersTimeout: 60_000,
  bodyTimeout: 120_000,
  keepAliveTimeout: 15_000,
  keepAliveMaxTimeout: 60_000,
  pipelining: 1
})

function defaultHedgeMs(settings) {
  if (settings.hedgeAfterMs != null) return Math.max(0, Number(settings.hedgeAfterMs) || 0)
  if (process.env.NODE_ENV === 'test' || process.env.NODE_TEST_CONTEXT) return 0
  const envVal = Number(process.env.SAMLENG_LLM_HEDGE_MS)
  return Number.isFinite(envVal) && envVal >= 0 ? envVal : 45000
}

export async function runWithHedge(fn, { signal, hedgeAfterMs = 0 } = {}) {
  if (!hedgeAfterMs || hedgeAfterMs <= 0) return fn(signal)
  const linkAbort = (ctrl) => {
    if (!signal) return () => {}
    if (signal.aborted) { ctrl.abort(signal.reason); return () => {} }
    const onAbort = () => ctrl.abort(signal.reason)
    signal.addEventListener('abort', onAbort, { once: true })
    return () => signal.removeEventListener('abort', onAbort)
  }
  const c1 = new AbortController()
  const c2 = new AbortController()
  const u1 = linkAbort(c1)
  const u2 = linkAbort(c2)
  let timer = null
  let settled = false
  let errors = []
  let active = 1

  return new Promise((resolve, reject) => {
    const cleanup = () => { clearTimeout(timer); u1(); u2() }
    const succeed = (val, loser) => {
      if (settled) return
      settled = true
      cleanup()
      try { loser?.abort(new Error('Hedged winner settled')) } catch {}
      resolve(val)
    }
    const fail = (err) => {
      if (settled) return
      errors.push(err)
      active--
      if (signal?.aborted || active <= 0) {
        settled = true
        cleanup()
        reject(errors[0])
      }
    }
    Promise.resolve().then(() => fn(c1.signal)).then(v => succeed(v, c2), fail)
    timer = setTimeout(() => {
      if (settled || signal?.aborted) return
      active++
      Promise.resolve().then(() => fn(c2.signal)).then(v => succeed(v, c1), fail)
    }, hedgeAfterMs)
  })
}
function resolveFallbackGeminiKeys(settings) {
  if (Array.isArray(settings?.fallbackGeminiKeys) && settings.fallbackGeminiKeys.length) {
    return settings.fallbackGeminiKeys.filter(Boolean)
  }
  const rawEnvKeys = settings?.fetchImpl === undefined ? (process.env.GEMINI_API_KEYS || process.env.GEMINI_API_KEY || '') : ''
  return rawEnvKeys ? rawEnvKeys.split(/[\n,]/).map(k => k.trim()).filter(Boolean) : []
}
const boundedSignal = (signal, timeoutMs = 120000) => AbortSignal.any([...(signal ? [signal] : []), AbortSignal.timeout(timeoutMs)])
export function parseProvider403Metadata(raw = '', apiKey = '') {
  const text = String(raw || '')
  let validationUrl = ''
  const isHttpsUrl = (val) => {
    if (typeof val !== 'string' || !val.trim()) return false
    try {
      return new URL(val.trim()).protocol === 'https:'
    } catch {
      return false
    }
  }
  try {
    const parsed = JSON.parse(text)
    const candidates = [
      parsed?.error?.metadata?.validation_url,
      parsed?.metadata?.validation_url,
      parsed?.validation_url
    ]
    if (Array.isArray(parsed?.error?.details)) {
      for (const d of parsed.error.details) {
        candidates.push(d?.metadata?.validation_url, d?.validation_url)
      }
    }
    for (const c of candidates) {
      if (isHttpsUrl(c)) {
        validationUrl = c.trim()
        break
      }
    }
  } catch {}
  if (!validationUrl && /VALIDATION_REQUIRED/i.test(text)) {
    const match = text.match(/https:\/\/[^\s"'<>]+/)
    if (match && isHttpsUrl(match[0])) validationUrl = match[0]
  }
  if (validationUrl && apiKey) {
    validationUrl = validationUrl.replaceAll(apiKey, '[REDACTED]')
  }
  const isValidationRequired = Boolean(validationUrl) || /VALIDATION_REQUIRED/i.test(text)
  const isTosDisabled = !isValidationRequired && /Terms of Service|TOS_VIOLATION|service.*disabled/i.test(text)
  return {
    validationUrl: validationUrl || null,
    isValidationRequired,
    isTosDisabled
  }
}

export function providerHttpError(status, provider = null, detailMessage = '', meta = {}) {
  const detail = ({401:'Credential rejected',403:'Access denied',402:'Account allowance exhausted',429:'Rate or account allowance limit reached'})[status] || 'Provider request failed'
  const extra = detailMessage ? `: ${detailMessage}` : ''
  const error=new Error(`${detail} (HTTP ${status})${extra}. Check provider settings and account usage.`);error.retryable=provider==='9router' && [429,500,502,503,504].includes(Number(status));error.providerStatus=status;error.httpStatus=status
  if (meta?.validationUrl) error.validationUrl = meta.validationUrl
  if (meta?.isValidationRequired) error.isValidationRequired = true
  if (meta?.isTosDisabled) error.isTosDisabled = true
  return error
}
async function readProviderHttpError(response, provider, apiKey = '') {
  let detailMessage = ''
  let meta = {}
  try {
    const raw = typeof response.text === 'function' ? await response.text() : ''
    if (raw) {
      if (Number(response.status) === 403) {
        meta = parseProvider403Metadata(raw, apiKey)
      }
      let extracted = ''
      try {
        const parsed = JSON.parse(raw)
        extracted = parsed?.error?.message || parsed?.message || ''
      } catch {
        extracted = raw
      }
      const clean = apiKey ? String(extracted).replaceAll(apiKey, '[REDACTED]') : String(extracted)
      detailMessage = clean.replace(/\s+/g, ' ').trim().slice(0, 180)
    }
  } catch {}
  return providerHttpError(response.status, provider, detailMessage, meta)
}
export async function discoverCodeCraftModels(apiKey, {fetchImpl=fetch, signal}={}) {
  let response
  try { response=await fetchImpl(`${CODECRAFT_ORIGIN}/models`,{headers:{Authorization:`Bearer ${apiKey}`},signal:boundedSignal(signal,10000),redirect:'error'}) } catch { throw new Error('Provider verification failed or timed out. Settings were not saved.') }
  if(!response.ok) {throw await readProviderHttpError(response, 'codecraft', apiKey)}
  const body=await response.json().catch(()=>null)
  if(!Array.isArray(body?.data)) throw new Error('Provider returned an invalid model list.')
  return body.data.filter(m=>m && typeof m.id==='string' && /^[A-Za-z0-9][A-Za-z0-9._:/-]{0,150}$/.test(m.id)).map(m=>({id:m.id,type:typeof m.type==='string'?m.type:null,jsonMode:Array.isArray(m.capabilities)?m.capabilities.includes('json_mode'):m.capabilities?.json_mode===true}))
}
export function repairJsonStrings(raw) {
  let out = '', inString = false, escaped = false
  for (let i = 0; i < raw.length; i++) {
    const ch = raw[i]
    if (escaped) { out += ch; escaped = false; continue }
    if (inString) {
      if (ch === '\\') { out += ch; escaped = true; continue }
      if (ch === '"') { out += ch; inString = false; continue }
      if (ch === '\n') { out += '\\n'; continue }
      if (ch === '\r') { out += '\\r'; continue }
      if (ch === '\t') { out += '\\t'; continue }
      out += ch
    } else {
      if (ch === '"') { inString = true; out += ch; continue }
      if (ch === ',') {
        let j = i + 1
        while (j < raw.length && /\s/.test(raw[j])) j++
        if (raw[j] === '}' || raw[j] === ']') continue
      }
      out += ch
    }
  }
  return out.replace(
    /(:\s*)(-?\d+(?:\.\d+)?)\s*\/\s*(-?\d+(?:\.\d+)?)(?=\s*[,}\]])/g,
    (match, prefix, num, den) => Number(den) !== 0 ? `${prefix}${Number((Number(num) / Number(den)).toFixed(6))}` : match
  )
}

async function generateSingle({provider='gemini',apiKey,baseUrl,model,prompt,systemPrompt,contentParts,schema,temperature=.3,fetchImpl=fetch,signal,timeoutMs=120000,maxTokens,reasoningEffort}) {
  if(provider==='agy-acp') {
    const startedAt = Date.now()
    const { generateAgyAcpText } = await import('./agyAcpService.js')
    const acpRes = await generateAgyAcpText({ model: model || 'gemini-3.8-flash', prompt, systemPrompt, schema, timeoutMs, signal })
    const rawText = String(acpRes?.text || '').trim()
    const fenceMatch = rawText.match(/^```(?:json)?\s*\r?\n([\s\S]*?)\r?\n?```$/i)
    const candidateJson = fenceMatch ? fenceMatch[1].trim() : rawText
    let parsed
    try { parsed = JSON.parse(candidateJson) } catch { parsed = JSON.parse(repairJsonStrings(candidateJson)) }
    const data = (parsed && typeof parsed === 'object' && Object.hasOwn(parsed, 'result')) ? parsed.result : parsed
    return {
      data,
      evidence: { provider: 'agy-acp', model: model || 'gemini-3.8-flash', sessionId: acpRes.sessionId || null, latencyMs: Date.now() - startedAt }
    }
  }
  if((!apiKey && provider!=='litellm' && provider!=='hymt3' && provider!=='colibri') || !model) throw new Error('Configure the selected text provider, key and model in Settings.')
  const openai=provider==='codecraft' || provider==='9router' || provider==='litellm' || provider==='hymt3' || provider==='colibri'
  let origin=provider==='9router'?NINEROUTER_ORIGIN:provider==='litellm'?normalizeOpenAiOrigin(baseUrl || DEFAULT_LITELLM_ORIGIN):provider==='hymt3'?normalizeOpenAiOrigin(baseUrl || DEFAULT_HYMT3_ORIGIN):provider==='colibri'?normalizeOpenAiOrigin(baseUrl || DEFAULT_COLIBRI_ORIGIN):CODECRAFT_ORIGIN
  if(provider==='hymt3' && fetchImpl===fetch && process.env.NODE_ENV!=='test' && !process.env.NODE_TEST_CONTEXT) {
    const { ensureHyMt3Server } = await import('./hyMt3Service.js')
    const srv = await ensureHyMt3Server({ baseUrl: origin, fetchImpl, signal })
    origin = srv.origin
  }
  if(!openai && provider!=='gemini') throw new Error('Unknown text provider.')
  const thinkingConfig=/^gemini-3\.8-flash/.test(model)?{thinkingConfig:{thinkingLevel:'low'}}:/^gemini-2\.5-flash/.test(model)?{thinkingConfig:{thinkingBudget:0}}:{}
  const generationConfig={responseMimeType:'application/json',...(schema?{responseJsonSchema:schema}:{}),...(!/^gemini-3/.test(model)?{temperature}: {}),...thinkingConfig}
  const userContent=openai && Array.isArray(contentParts) && contentParts.length ? contentParts : prompt
  const systemText = [systemPrompt, `Return a JSON object with exactly one property "result" containing the requested output (including arrays). ${schema?`The result must match this JSON schema: ${JSON.stringify(schema)}`:''}`].filter(Boolean).join('\n\n')
  const body=openai ? {model,messages:[{role:'system',content:systemText},{role:'user',content:userContent}],response_format:{type:'json_object'},temperature,...(provider==='9router'?{stream:true,reasoning_effort:reasoningEffort || 'low'}:{}),...(maxTokens?{max_tokens:maxTokens}:{})} : {...(systemPrompt?{systemInstruction:{parts:[{text:systemPrompt}]}}:{}),contents:[{parts:[{text:prompt}]}],generationConfig}
  const startedAt=Date.now()
  let response
  try {response=await fetchImpl(openai?`${origin}/chat/completions`:`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`,{method:'POST',headers:{'Content-Type':'application/json',...(provider==='9router' && fetchImpl!==fetch?{Connection:'close'}:{}),...(openai?(apiKey?{Authorization:`Bearer ${apiKey}`}:{}):{'x-goog-api-key':apiKey})},body:JSON.stringify(body),signal:boundedSignal(signal,timeoutMs),redirect:'error',...(provider==='9router' && fetchImpl===fetch?{dispatcher:nineRouterDispatcher}:{})})} catch(error) {if(signal?.aborted)throw signal.reason;const rawMsg=typeof error.message==='string'?error.message:'network failure';const cleanMsg=apiKey?rawMsg.replaceAll(apiKey,'[REDACTED]'):rawMsg;const code=error.code || error.cause?.code;const isSocketDrop=['UND_ERR_SOCKET','ECONNREFUSED','ECONNRESET'].includes(code);if(provider==='9router' && process.env.NODE_ENV!=='test' && code==='ECONNREFUSED'){await import('./nineRouterService.js').then(m=>m.startNineRouterProcess()).catch(()=>{})}const detail=code && cleanMsg==='fetch failed'?`${cleanMsg} (${code})`:cleanMsg;const safe=new Error(`Text provider request failed or timed out: ${detail}`);if(code)safe.code=code;if(provider==='9router' && isSocketDrop)safe.retryAfterMs=500;safe.retryable=true;throw safe}
  if(!response.ok) {throw await readProviderHttpError(response, provider, apiKey)}
  const contentType=response.headers?.get?.('content-type') || ''
  let result=null
  if(openai && contentType.includes('text/event-stream') && (typeof response.body?.getReader==='function' || typeof response.text==='function')) {
    let content='',finishReason=null,usage=null,sawDone=false,sseError=null,rawTail=''
    const processSseLine = (line) => {
      const trimmed=line.trim()
      if(!trimmed.startsWith('data:')) return false
      const payload=trimmed.slice(5).trim()
      if(payload==='[DONE]') { sawDone=true; return true }
      try {
        const chunk=JSON.parse(payload)
        if(chunk?.error) sseError=chunk.error.message || JSON.stringify(chunk.error)
        const choice=chunk?.choices?.[0]
        if(typeof choice?.delta?.content==='string') content+=choice.delta.content
        if(typeof choice?.finish_reason==='string' && choice.finish_reason) finishReason=choice.finish_reason.toLowerCase()
        if(chunk?.usage) usage=chunk.usage
      } catch {}
      return false
    }
    if (typeof response.body?.getReader === 'function') {
      const reader = response.body.getReader()
      const decoder = new TextDecoder('utf-8')
      let buffer = ''
      try {
        while (true) {
          const { value, done } = await reader.read()
          if (done) break
          const textChunk = decoder.decode(value, { stream: true })
          rawTail = (rawTail + textChunk).slice(-200)
          buffer += textChunk
          const lines = buffer.split(/\r?\n/)
          buffer = lines.pop() ?? ''
          for (const line of lines) {
            const isDone = processSseLine(line)
            if (sseError || isDone) break
          }
          if (sseError || sawDone) break
        }
        if (!sseError && !sawDone && buffer) processSseLine(buffer)
      } finally {
        reader.cancel().catch(() => {})
      }
    } else {
      const rawSse=await response.text().catch(()=>'')
      rawTail = rawSse.slice(-200)
      for(const line of rawSse.split(/\r?\n/)) {
        const isDone = processSseLine(line)
        if (sseError || isDone) break
      }
    }
    if(sseError) {
      const cleanErr=apiKey?String(sseError).replaceAll(apiKey,'[REDACTED]'):String(sseError)
      console.warn(`[TextProvider] SSE stream error (${provider}/${model}): ${cleanErr.slice(0,200)}`)
      const err=new Error(`Text provider SSE error: ${cleanErr.slice(0,160)}`)
      err.retryable=true;err.retryAfterMs=2000;throw err
    }
    if(sawDone && !finishReason && content) finishReason='stop'
    if(finishReason!=='stop') {
      console.warn(`[TextProvider] Incomplete SSE (${provider}/${model}): finish=${finishReason}, sawDone=${sawDone}, len=${content.length}, tail=${JSON.stringify(rawTail)}`)
    }
    if(provider==='9router' && !sawDone && content.length===0 && !finishReason) {
      const err=new Error('Text provider SSE stream ended empty.')
      err.retryable=true;err.emptySseDrop=true;err.retryAfterMs=400;throw err
    }
    result={choices:[{finish_reason:finishReason,message:{content}}],usage}
  } else {
    result=await response.json().catch(()=>null)
  }
  const retryableError = message => {
    const err = new Error(message)
    err.retryable = true
    return err
  }
  if(openai && result?.choices?.[0]?.finish_reason!=='stop') throw retryableError('Text provider response was incomplete.')
  const text=openai?result?.choices?.[0]?.message?.content:result?.candidates?.[0]?.content?.parts?.filter(p=>p.text && !p.thought).map(p=>p.text).join('')
  // Some 9router and Gemini models wrap JSON in a complete markdown fence despite JSON mode.
  const trimmedText = typeof text === 'string' ? text.replace(/^\uFEFF/, '').trim() : text
  const fenced=(provider==='9router' || provider==='gemini' || provider==='litellm' || provider==='colibri') && typeof trimmedText==='string' ? trimmedText.match(/^```(?:json)?[ \t]*\r?\n([\s\S]*?)\s*```$/) : null
  const jsonText = fenced ? fenced[1] : (typeof text === 'string' ? text.replace(/^\uFEFF/, '') : text)
  let parsed
  try {parsed=JSON.parse(jsonText)} catch(parseErr) {
    if ((provider==='9router' || provider==='gemini') && typeof jsonText==='string') {
      try {parsed=JSON.parse(repairJsonStrings(jsonText))} catch {
        console.warn(`[TextProvider] Malformed JSON (${provider}/${model}): ${parseErr.message}; head=${JSON.stringify(jsonText.slice(0,160))}; tail=${JSON.stringify(jsonText.slice(-160))}`)
        throw retryableError('Text provider returned malformed JSON.')
      }
    } else {
      throw retryableError('Text provider returned malformed JSON.')
    }
  }
  if(openai && (!parsed || !Object.hasOwn(parsed,'result'))) throw retryableError('Text provider returned an invalid JSON envelope.')
  const cachedTokensVal = openai ? (Number.isFinite(result.usage?.prompt_tokens_details?.cached_tokens) ? result.usage.prompt_tokens_details.cached_tokens : (Number.isFinite(result.usage?.cached_tokens) ? result.usage.cached_tokens : null)) : null
  const usage=openai?{
    totalTokens:Number.isFinite(result.usage?.total_tokens)?result.usage.total_tokens:null,
    promptTokens:Number.isFinite(result.usage?.prompt_tokens)?result.usage.prompt_tokens:null,
    completionTokens:Number.isFinite(result.usage?.completion_tokens)?result.usage.completion_tokens:null,
    ...(cachedTokensVal!==null?{cachedTokens:cachedTokensVal}:{})
  }:result?.usageMetadata || null
  const cachedTokens = openai ? (usage?.cachedTokens || 0) : (usage?.cachedContentTokenCount || 0)
  if (cachedTokens > 0) {
    console.info(`[ImplicitCache] HIT (${provider}/${model}): ${cachedTokens} cached tokens`)
  }
  // Per-request latency belongs in evidence: it is the only way to tell whether a
  // long analysis is provider generation time or local work without guessing.
  return {data:openai?parsed.result:parsed,model,evidence:{provider,model,usage,durationMs:Date.now()-startedAt}}
}

let textKeyCursor = 0

export async function generateText(settings) {
  const provider = settings.provider || 'gemini'
  const fallbackOrder = ['gemini-3.8-flash','gemini-3.7-flash','gemini-3.5-flash','gemini-3.6-flash','gemini-3.1-flash-lite']
  const nineRouterFallbackOrder = ['ag/gemini-4-hydrogen-low','ag/gemini-4-hydrogen','ag/gemini-4-hydrogen-medium']
  const models = provider === 'gemini' && settings.allowModelFallback ? [...new Set([settings.model, ...fallbackOrder])] : [settings.model]
  const rawPool = Array.isArray(settings.apiKeys) && settings.apiKeys.length
    ? settings.apiKeys.filter(Boolean)
    : (typeof settings.apiKey === 'string' && settings.apiKey.includes(',')
      ? settings.apiKey.split(',').map(k => k.trim()).filter(Boolean)
      : [settings.apiKey].filter(Boolean))
  const keys = rawPool.length ? rawPool : [settings.apiKey]

  // Provider health is process-wide and survives across calls (see providerHealth.js):
  // a key that is out of credit, or a model that keeps returning 429, is skipped
  // for a cooling-off window instead of being rediscovered on all ~110 calls of a
  // long drama. A cooling-off is advisory, never a hard gate — when every
  // candidate is cooling the call probes anyway rather than stalling the pipeline.
  const health = settings.healthRegistry || providerHealth
  const keysToTryFor = keys.length > 1 ? keys.length : 1
  const useRoundRobin = settings.roundRobin === true || (settings.roundRobin !== false && !settings.healthRegistry)
  const rrOffset = (keysToTryFor > 1 && useRoundRobin) ? (textKeyCursor++ % keysToTryFor) : 0
  const identityOf = (model, keyIdx) => providerHealthId({ provider, apiKey: keys[keyIdx], keyId: settings.keyId, model })
  const candidates = []
  for (let index = 0; index < models.length; index++)
    for (let keyIdx = 0; keyIdx < keysToTryFor; keyIdx++) candidates.push({ id: identityOf(models[index], keyIdx) })
  const probeAll = candidates.every(candidate => health.isOpen(candidate.id))
  const isTestCtx = process.env.NODE_ENV === 'test' || Boolean(process.env.NODE_TEST_CONTEXT)
  const fallbackKeysAvailable = provider === '9router' && settings.allowProviderFallback !== false && !settings.signal?.aborted && resolveFallbackGeminiKeys(settings).length > 0
  const explicitCliProxy = Boolean(settings.cliProxyBaseUrl || (!isTestCtx && process.env.CLIPROXY_BASE_URL))
  const skipOpenNineRouter = probeAll && (fallbackKeysAvailable || explicitCliProxy)

  let lastError
  modelLoop: for (let index = 0; index < models.length && !skipOpenNineRouter; index++) {
    const model = models[index]
    const keysToTry = keys.length > 1 ? keys.length : 1

    // Exponential back-off between model fallbacks on 429/503:
    // wait 1s before 2nd model, 2s before 3rd, capped at 8s.
    if (index > 0 && lastError && [429, 503].includes(lastError.providerStatus)) {
      const baseWait = Math.min(8000, 1000 * Math.pow(2, index - 1))
      const waitMs = Math.round(baseWait * (0.75 + Math.random() * 0.5))
      settings.onStage?.({ stage: 'retry-wait', status: 'waiting', model, waitMs, attempt: index + 1, totalModels: models.length })
      await new Promise(resolve => setTimeout(resolve, waitMs))
      if (settings.signal?.aborted) throw lastError
    }

    for (let kStep = 0; kStep < keysToTry; kStep++) {
      const keyIdx = (rrOffset + kStep) % keysToTry
      const apiKey = keys[keyIdx]
      const healthId = identityOf(model, keyIdx)
      if (!probeAll && health.isOpen(healthId)) {
        // Nothing reaches the caller on a skipped candidate, so the failover is
        // safe: no partial output can be duplicated by moving on.
        try {
          settings.onStage?.({
            stage: 'generation',
            status: 'deferred',
            provider,
            model,
            reason: 'provider-health',
            cooldownRemainingMs: health.cooldownRemaining(healthId),
            keyIndex: keyIdx,
            totalKeys: keys.length,
            timestampUtc: new Date().toISOString()
          })
        } catch {}
        continue
      }
      const started = performance.now()
      const report = (status, details = {}) => {
        try {
          settings.onStage?.({
            stage: 'generation',
            status,
            provider,
            model,
            timestampUtc: new Date().toISOString(),
            durationMs: performance.now() - started,
            ...details
          })
        } catch {}
      }
      report('started', { keyIndex: keyIdx, totalKeys: keys.length })
      const isDnsOrOfflineError = err => {
        if (!err) return false
        const code = String(err.code || err.cause?.code || '')
        if (code === 'ENOTFOUND' || code === 'EAI_AGAIN') return true
        return /\b(?:no such host|ENOTFOUND|EAI_AGAIN)\b/i.test(String(err.message || ''))
      }
      const isTransportDrop = err => {
        if (!err || err.providerStatus) return false
        const code = err.code || err.cause?.code
        return err.emptySseDrop === true || (provider === '9router' && err.retryable === true) || TRANSIENT_NETWORK_CODES.has(code) || (err.retryable === true && /timed out|fetch failed|network failure/i.test(err.message))
      }
      const maxTransportRetries = provider === '9router' ? 1 : 2
      const gate = provider === '9router' ? (settings.nineRouterGate || nineRouterGate) : null
      for (let transportAttempt = 0; transportAttempt <= maxTransportRetries; transportAttempt++) {
        try {
          const hedgeMs = defaultHedgeMs(settings)
          const invokeSingle = () => runWithHedge(sig => generateSingle({ ...settings, signal: sig, provider, model, apiKey }), { signal: settings.signal, hedgeAfterMs: hedgeMs })
          const result = gate ? await gate(invokeSingle, { signal: settings.signal }) : await invokeSingle()
          health.recordSuccess(healthId)
          report('complete', {
            switchedModel: model !== settings.model ? model : null,
            switchedKey: keyIdx > 0,
            cachedContentTokenCount: result?.evidence?.usage?.cachedContentTokenCount ?? result?.evidence?.usage?.cachedTokens ?? 0
          })
          return {
            ...result,
            switchedModel: model !== settings.model ? model : null,
            switchedKey: keyIdx > 0
          }
        } catch (error) {
          lastError = error
          if (settings.signal?.aborted) {
            health.recordFailure(healthId, error)
            report('failed', { httpStatus: error.providerStatus || null, errorName: error.name, keyIndex: keyIdx })
            throw error
          }
          const isTestEnv = process.env.NODE_ENV === 'test' || Boolean(process.env.NODE_TEST_CONTEXT)
          const dnsOffline = isDnsOrOfflineError(error)
          if ((isTransportDrop(error) || dnsOffline || (!isTestEnv && error.providerStatus === 503 && transportAttempt === 0)) && transportAttempt < maxTransportRetries) {
            const waitMs = isTestEnv ? 10 : (error.retryAfterMs || (dnsOffline ? 2000 * (transportAttempt + 1) : (error.providerStatus === 503 ? 1200 + Math.floor(Math.random() * 600) : 1500 * (transportAttempt + 1))))
            settings.onStage?.({
              stage: 'retry-wait',
              status: 'waiting',
              provider,
              model,
              waitMs,
              attempt: transportAttempt + 2,
              causeCode: error.code || error.cause?.code || (dnsOffline ? 'ENOTFOUND' : null)
            })
            await new Promise(resolve => setTimeout(resolve, waitMs))
            if (settings.signal?.aborted) throw error
            continue
          }
          const isValidationRequired = Boolean(error.isValidationRequired)
          if (isValidationRequired) {
            settings.onStage?.({
              stage: 'provider-auth-validation',
              status: 'validation_required',
              provider,
              model,
              validationUrl: error.validationUrl || null
            })
          }
          const isTosOrBan = error.providerStatus === 403 && !isValidationRequired
          const healthOpts = provider === '9router'
            ? {
                ...(fallbackKeysAvailable ? { softTripAfter: (isTosOrBan || isValidationRequired) ? 1 : 2 } : {}),
                maxCooldownMs: isTosOrBan ? 30 * 60_000 : (isValidationRequired ? 5 * 60_000 : 120_000)
              }
            : (fallbackKeysAvailable ? { softTripAfter: 2 } : undefined)
          const tripped = dnsOffline ? { tripped: false, hard: false } : health.recordFailure(healthId, error, healthOpts)
          report('failed', {
            httpStatus: error.providerStatus || null,
            errorName: error.name,
            keyIndex: keyIdx,
            ...(tripped.tripped ? { breakerTripped: true, breakerReason: tripped.hard ? 'deterministic' : 'transient' } : {})
          })
          if (provider === '9router' && error.providerStatus === 404 && settings.allowModelFallback !== false) {
            let candidateList = nineRouterFallbackOrder
            if (!settings.fetchImpl && process.env.NODE_ENV !== 'test' && !process.env.NODE_TEST_CONTEXT) {
              try {
                const { discoverNineRouterModels } = await import('./nineRouterService.js')
                const discovered = await discoverNineRouterModels({ apiKey })
                if (Array.isArray(discovered) && discovered.length > 0) candidateList = discovered
              } catch {}
            }
            for (const alt of candidateList) {
              if (!models.includes(alt)) models.push(alt)
            }
          }
          if (provider === '9router' && error.providerStatus === 404 && index < models.length - 1) {
            break
          }
          if (provider === '9router' && kStep < keysToTry - 1) {
            break
          }
          if (provider === 'gemini' && [401, 402, 403, 429].includes(error.providerStatus) && kStep < keysToTry - 1) {
            break
          }
          if (provider === 'gemini' && settings.allowModelFallback && [404, 429, 503].includes(error.providerStatus) && index < models.length - 1) {
            break
          }
          if (provider === '9router' && settings.allowProviderFallback !== false) {
            break modelLoop
          }
          throw error
        }
      }
    }
  }
  // All models and keys exhausted — if 9router failed, try CLIProxyAPI (Tier 2) before
  // failing over to direct Gemini API (Tier 3) instead of interrupting dubbing.
  if (provider === '9router' && settings.allowProviderFallback !== false && !settings.signal?.aborted) {
    const isTestCtx = process.env.NODE_ENV === 'test' || Boolean(process.env.NODE_TEST_CONTEXT)
    const allowGeminiWeb = settings.allowGeminiWebFallback !== false
      && process.env.GEMINI_WEB_FALLBACK_ENABLED !== 'false'
      && (settings.allowGeminiWebFallback === true || Boolean(settings.geminiWebBaseUrl) || !isTestCtx)
    if (allowGeminiWeb) {
      const geminiWebOrigin = normalizeOpenAiOrigin(
        settings.geminiWebBaseUrl || process.env.GEMINI_WEB_BASE_URL,
        GEMINI_WEB_BASE_URL
      )
      let geminiWebAlive = settings.geminiWebBaseUrl
        ? true
        : await isGeminiWebAlive(500, settings.fetchImpl || fetch)
      if (!geminiWebAlive && !settings.geminiWebBaseUrl && isGeminiWebInstalled()) {
        const booted = await startGeminiWebProcess()
        geminiWebAlive = Boolean(booted?.success)
      }
      if (geminiWebAlive) {
        const geminiWebModel = settings.geminiWebModel
          || process.env.GEMINI_WEB_MODEL
          || (hasGeminiWebCookies() ? 'gemini-4-hydrogen' : 'gemini-3.6-flash')
        const geminiWebKey = settings.geminiWebApiKey || GEMINI_WEB_API_KEY
        console.warn(`[TextProvider] Failing over to default gemini-web2api-go (${geminiWebModel})...`)
        settings.onStage?.({ stage: 'provider-failover', status: 'switching', from: '9router', to: 'gemini-web', model: geminiWebModel })
        try {
          const webResult = await generateText({
            ...settings,
            provider: 'litellm',
            baseUrl: geminiWebOrigin,
            apiKey: geminiWebKey,
            model: geminiWebModel,
            allowModelFallback: false,
            allowProviderFallback: false
          })
          return {
            ...webResult,
            text: stripGeminiWebUiTags(webResult.text)
          }
        } catch (geminiWebErr) {
          lastError = geminiWebErr
          console.warn(`[TextProvider] gemini-web2api-go failed (${geminiWebErr?.message || 'unknown'}); cascading to next fallback...`)
        }
      }
    }
    let cliProxyBase = settings.cliProxyBaseUrl || (isTestCtx ? '' : process.env.CLIPROXY_BASE_URL) || ''
    if (!cliProxyBase && settings.allowCliProxyFallback !== false && !settings.fetchImpl && !isTestCtx) {
      try {
        const probe = await fetch(DEFAULT_CLIPROXY_ORIGIN.replace(/\/v1\/?$/, '/'), { signal: AbortSignal.timeout(150) })
        if (probe.status < 500) cliProxyBase = DEFAULT_CLIPROXY_ORIGIN
      } catch {}
    }
    const isTosPause = lastError?.providerStatus === 403 && !lastError?.isValidationRequired
    if (cliProxyBase && settings.allowCliProxyFallback !== false && !isTosPause) {
      const cliProxyOrigin = normalizeOpenAiOrigin(cliProxyBase, DEFAULT_CLIPROXY_ORIGIN)
      const cliProxyModel = settings.cliProxyModel || process.env.CLIPROXY_MODEL || 'gemini-2.5-flash'
      const cliProxyKey = settings.cliProxyApiKey || process.env.CLIPROXY_API_KEY || 'cliproxy-local'
      const reason = skipOpenNineRouter ? 'circuit breaker open' : (lastError?.message || lastError?.name || 'unknown')
      console.warn(`[TextProvider] 9router failed (${reason}); trying CLIProxyAPI (${cliProxyModel})...`)
      settings.onStage?.({ stage: 'provider-failover', status: 'switching', from: '9router', to: 'cliproxy', model: cliProxyModel })
      try {
        return await generateText({
          ...settings,
          provider: 'litellm',
          baseUrl: cliProxyOrigin,
          apiKey: cliProxyKey,
          model: cliProxyModel,
          allowModelFallback: false,
          allowProviderFallback: false
        })
      } catch (cliProxyErr) {
        lastError = cliProxyErr
        console.warn(`[TextProvider] CLIProxyAPI failed (${cliProxyErr?.message || 'unknown'}); cascading to direct Gemini...`)
      }
    }
    const fallbackKeys = resolveFallbackGeminiKeys(settings)
    if (fallbackKeys.length > 0) {
      const fallbackModel = settings.fallbackGeminiModel || process.env.GEMINI_MODEL || 'gemini-3.8-flash'
      const reason = skipOpenNineRouter ? 'circuit breaker open' : (lastError?.message || lastError?.name || 'unknown')
      console.warn(`[TextProvider] 9router failed (${reason}); failing over to direct Gemini (${fallbackModel})...`)
      settings.onStage?.({ stage: 'provider-failover', status: 'switching', from: '9router', to: 'gemini', model: fallbackModel })
      return generateText({
        ...settings,
        provider: 'gemini',
        apiKeys: fallbackKeys,
        apiKey: fallbackKeys[0],
        model: fallbackModel,
        allowModelFallback: true,
        allowProviderFallback: false
      })
    }
  }
  if ((provider === 'hymt3' || provider === 'agy-acp') && settings.allowProviderFallback !== false && !settings.signal?.aborted) {
    const fallbackKeys = resolveFallbackGeminiKeys(settings)
    if (fallbackKeys.length > 0) {
      const fallbackModel = settings.fallbackGeminiModel || process.env.GEMINI_MODEL || 'gemini-3.8-flash'
      const reason = lastError?.message || lastError?.name || 'unavailable'
      console.warn(`[TextProvider] ${provider} failed (${reason}); failing over to direct Gemini (${fallbackModel})...`)
      settings.onStage?.({ stage: 'provider-failover', status: 'switching', from: provider, to: 'gemini', model: fallbackModel })
      return generateText({
        ...settings,
        provider: 'gemini',
        apiKeys: fallbackKeys,
        apiKey: fallbackKeys[0],
        model: fallbackModel,
        allowModelFallback: true,
        allowProviderFallback: false
      })
    }
  }
  if (lastError) {
    const status = lastError.providerStatus
    if (status === 429) lastError.message = `Gemini API rate limit hit on all ${models.length} model variants. Wait a minute then retry.`
    else if (status === 503) lastError.message = `Gemini API unavailable (503) on all ${models.length} model variants. Service may be down — retry shortly.`
    throw lastError
  }
  throw new Error('Text provider returned no result after exhausting all model variants.')
}
