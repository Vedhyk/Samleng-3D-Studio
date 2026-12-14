import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'
import http from 'node:http'
import crypto from 'node:crypto'
import { spawn } from 'node:child_process'
import { DatabaseSync } from 'node:sqlite'
import { fileURLToPath } from 'node:url'
import { NINEROUTER_ORIGIN, NINEROUTER_PORT, generateText, parseProvider403Metadata } from './textProvider.js'
import { writeEnvironment } from './providerConfig.js'

const S3D_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
// Independent 9router instance: own data dir, own binary, own port (default 20129).
const NINEROUTER_HOME = process.env.S3D_NINEROUTER_HOME || path.join(S3D_ROOT, 'runtime', '9router')
const NINEROUTER_DB_PATH = path.join(NINEROUTER_HOME, 'db', 'data.sqlite')
const NINEROUTER_GO_BIN = process.env.S3D_NINEROUTER_BIN || path.join(S3D_ROOT, 'bin', '9router-go')
const NINEROUTER_BIN = path.join(os.homedir(), '.npm-global', 'bin', '9router')
const NINEROUTER_JWT_SECRET_PATH = path.join(NINEROUTER_HOME, 'jwt-secret')

let _childProcess = null
let _startPromise = null
let _oauthServer = null
const _pendingOAuth = new Map()
const _quotaMemoryCache = new Map()
const QUOTA_CACHE_TTL_MS = 60000

/**
 * Render clean HTML page for Google OAuth callback on port 8080.
 * Follows zero-emoji house rule.
 */
function renderOAuthCallbackHtml(success, message) {
  const safeMsg = String(message)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${success ? 'Authentication Successful' : 'Authentication Failed'}</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: #090d16;
      color: #f8fafc;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      padding: 20px;
    }
    .card {
      background: #111827;
      border: 1px solid ${success ? '#10b981' : '#ef4444'};
      border-radius: 14px;
      padding: 36px 28px;
      max-width: 440px;
      width: 100%;
      text-align: center;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.7);
    }
    .badge {
      display: inline-flex;
      width: 52px;
      height: 52px;
      border-radius: 50%;
      background: ${success ? 'rgba(16, 185, 129, 0.15)' : 'rgba(239, 68, 68, 0.15)'};
      color: ${success ? '#10b981' : '#ef4444'};
      font-size: 26px;
      font-weight: bold;
      align-items: center;
      justify-content: center;
      margin-bottom: 18px;
    }
    h1 {
      font-size: 20px;
      font-weight: 700;
      color: #ffffff;
      margin-bottom: 10px;
      letter-spacing: -0.02em;
    }
    p {
      font-size: 13.5px;
      color: #94a3b8;
      line-height: 1.6;
      margin-bottom: 18px;
    }
    .sub {
      font-size: 11px;
      color: #64748b;
      margin-bottom: 0;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="badge">${success ? '&#10003;' : '&#10007;'}</div>
    <h1>${success ? 'Google Account Connected' : 'Connection Failed'}</h1>
    <p>${safeMsg}</p>
    <p class="sub">This authorization window will close automatically.</p>
  </div>
  <script>
    if (window.opener) {
      try {
        window.opener.postMessage({ type: 'NINEROUTER_OAUTH_SUCCESS', success: ${success} }, '*');
      } catch (e) {}
    }
    setTimeout(() => {
      try { window.close(); } catch (e) {}
    }, 2200);
  </script>
</body>
</html>`
}

/**
 * Ensure port 8080 HTTP server is listening to receive Google OAuth callback.
 */
function ensureOAuthCallbackServer() {
  if (_oauthServer) return

  _oauthServer = http.createServer(async (req, res) => {
    try {
      const url = new URL(req.url, 'http://localhost:8080')
      if (url.pathname === '/callback' || url.pathname === '/auth/callback') {
        const code = url.searchParams.get('code')
        const state = url.searchParams.get('state')
        const error = url.searchParams.get('error')

        if (error) {
          res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' })
          res.end(renderOAuthCallbackHtml(false, `Google OAuth rejected: ${error}`))
          return
        }

        if (!code) {
          res.writeHead(400, { 'Content-Type': 'text/html; charset=utf-8' })
          res.end(renderOAuthCallbackHtml(false, 'No authorization code returned from Google.'))
          return
        }

        const session = state ? _pendingOAuth.get(state) : null
        const codeVerifier = session?.codeVerifier || ''
        const redirectUri = session?.redirectUri || 'http://localhost:8080/callback'

        const authToken = getNineRouterAuthToken()
        const oauthProvider = session?.provider || 'antigravity'
        const exchangeRes = await fetch(`http://127.0.0.1:${NINEROUTER_PORT}/api/oauth/${oauthProvider}/exchange`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            ...(authToken ? { Cookie: `auth_token=${authToken}` } : {})
          },
          body: JSON.stringify({
            code,
            redirectUri,
            codeVerifier,
            state: state || ''
          })
        })

        const exchangeJson = await exchangeRes.json().catch(() => ({}))
        if (!exchangeRes.ok || exchangeJson.error) {
          const errMsg = exchangeJson.error || `HTTP ${exchangeRes.status}`
          res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' })
          res.end(renderOAuthCallbackHtml(false, `Token exchange failed: ${errMsg}`))
          return
        }

        if (state) _pendingOAuth.delete(state)
        _quotaMemoryCache.clear()

        const email = exchangeJson.connection?.email || 'Google Account'
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' })
        res.end(renderOAuthCallbackHtml(true, `${email} linked successfully to 9Router & Samleng Studio.`))
        return
      }

      res.writeHead(404, { 'Content-Type': 'text/plain' })
      res.end('Not found')
    } catch (err) {
      res.writeHead(500, { 'Content-Type': 'text/html; charset=utf-8' })
      res.end(renderOAuthCallbackHtml(false, `Authentication error: ${err.message}`))
    }
  })

  _oauthServer.listen(8080, '127.0.0.1', () => {
    // Port 8080 callback receiver active
  })

  _oauthServer.on('error', (err) => {
    if (err.code !== 'EADDRINUSE') {
      console.error('9Router OAuth callback server error:', err.message)
    }
  })
}

/**
 * Open SQLite database with read-only flag if file exists.
 */
function getDb() {
  if (!fs.existsSync(NINEROUTER_DB_PATH)) return null
  try {
    const db = new DatabaseSync(NINEROUTER_DB_PATH, { readOnly: false })
    try { db.exec('PRAGMA busy_timeout = 5000;') } catch {}
    return db
  } catch (err) {
    try {
      const db = new DatabaseSync(NINEROUTER_DB_PATH, { readOnly: true })
      try { db.exec('PRAGMA busy_timeout = 5000;') } catch {}
      return db
    } catch {
      return null
    }
  }
}

/**
 * Mint valid JWT auth token using 9Router's local secret.
 */
export function getNineRouterAuthToken() {
  if (!fs.existsSync(NINEROUTER_JWT_SECRET_PATH)) return null
  try {
    const secret = fs.readFileSync(NINEROUTER_JWT_SECRET_PATH, 'utf8').trim()
    if (!secret) return null
    const header = Buffer.from(JSON.stringify({ alg: 'HS256', typ: 'JWT' })).toString('base64url')
    const now = Math.floor(Date.now() / 1000)
    const payload = Buffer.from(JSON.stringify({ authenticated: true, iat: now, exp: now + 86400 })).toString('base64url')
    const data = `${header}.${payload}`
    const signature = crypto.createHmac('sha256', secret).update(data).digest('base64url')
    return `${data}.${signature}`
  } catch {
    return null
  }
}

/**
 * Check if 9router HTTP server is listening on the configured port.
 */
export const CLIPROXY_ORIGIN = process.env.CLIPROXY_BASE_URL || 'http://127.0.0.1:8317/v1'

/**
 * Check if CLIProxyAPI (local Gemini CLI / Codex / Claude proxy) is listening on port 8317.
 */
export async function isCliProxyAlive(timeoutMs = 600) {
  try {
    const base = CLIPROXY_ORIGIN.replace(/\/v1\/?$/, '')
    const res = await fetch(`${base}/`, { signal: AbortSignal.timeout(timeoutMs) })
    return res.status < 500
  } catch {
    return false
  }
}

export async function isNineRouterAlive(timeoutMs = 1500) {
  try {
    const res = await fetch(`${NINEROUTER_ORIGIN}/models`, {
      signal: AbortSignal.timeout(timeoutMs),
      redirect: 'error'
    }).catch(async () => {
      return await fetch(`http://127.0.0.1:${NINEROUTER_PORT}/`, {
        signal: AbortSignal.timeout(timeoutMs),
        redirect: 'error'
      })
    })
    return res.status < 500
  } catch {
    return false
  }
}

/**
 * Convert ISO reset date to human-readable relative countdown.
 * e.g. "in 4h 51m", "in 3d 14h", "in 25m", "Ready"
 */
function formatCountdown(resetAt) {
  if (!resetAt) return ''
  const diffMs = new Date(resetAt).getTime() - Date.now()
  if (diffMs <= 0) return 'Ready'
  const mins = Math.floor(diffMs / 60000)
  if (mins < 60) return `in ${mins}m`
  const hours = Math.floor(mins / 60)
  const remMins = mins % 60
  if (hours < 24) return `in ${hours}h ${remMins}m`
  const days = Math.floor(hours / 24)
  const remHours = hours % 24
  return `in ${days}d ${remHours}h`
}

/**
 * Format relative time ago for request logs.
 * e.g. "1m ago", "9m ago", "3d ago", "Just now"
 */
function formatTimeAgo(timestamp) {
  if (!timestamp) return 'Just now'
  const diffMs = Date.now() - new Date(timestamp).getTime()
  if (diffMs < 60000) return 'Just now'
  const mins = Math.floor(diffMs / 60000)
  if (mins < 60) return `${mins}m ago`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  return `${days}d ago`
}

/**
 * Fetch live quota details for an account via 9Router endpoint or cache.
 */
async function fetchAccountQuota(accountId, token, forceRefresh = false) {
  const cached = _quotaMemoryCache.get(accountId)
  if (!forceRefresh && cached && Date.now() - cached.fetchedAt < QUOTA_CACHE_TTL_MS) {
    return cached.quotas
  }

  if (!token) return cached?.quotas || null

  try {
    const res = await fetch(`http://127.0.0.1:${NINEROUTER_PORT}/api/usage/${accountId}`, {
      headers: { Cookie: `auth_token=${token}` },
      signal: AbortSignal.timeout(4500)
    })
    if (!res.ok) return cached?.quotas || null
    const json = await res.json()
    const rawQuotas = json.quotas || {}

    // Normalize quota buckets matching Reference Image 2
    const normalized = {
      gemini_session: rawQuotas.gemini_session ? {
        label: 'Gemini (5h)',
        used: rawQuotas.gemini_session.used || 0,
        total: rawQuotas.gemini_session.total || 1000,
        remainingPercentage: Math.round(rawQuotas.gemini_session.remainingPercentage ?? 100),
        resetAt: rawQuotas.gemini_session.resetAt,
        resetCountdown: formatCountdown(rawQuotas.gemini_session.resetAt)
      } : null,
      claude_gpt_session: rawQuotas.claude_gpt_session ? {
        label: 'Claude & GPT (5h)',
        used: rawQuotas.claude_gpt_session.used || 0,
        total: rawQuotas.claude_gpt_session.total || 1000,
        remainingPercentage: Math.round(rawQuotas.claude_gpt_session.remainingPercentage ?? 0),
        resetAt: rawQuotas.claude_gpt_session.resetAt,
        resetCountdown: formatCountdown(rawQuotas.claude_gpt_session.resetAt)
      } : null,
      gemini_image: rawQuotas['gemini-3.1-flash-image'] ? {
        label: 'Gemini 3.1 Flash Image',
        used: rawQuotas['gemini-3.1-flash-image'].used || 0,
        total: rawQuotas['gemini-3.1-flash-image'].total || 1000,
        remainingPercentage: Math.round(rawQuotas['gemini-3.1-flash-image'].remainingPercentage ?? 100),
        resetAt: rawQuotas['gemini-3.1-flash-image'].resetAt,
        resetCountdown: formatCountdown(rawQuotas['gemini-3.1-flash-image'].resetAt)
      } : null,
      gemini_weekly: rawQuotas.gemini_weekly ? {
        label: 'Gemini (Weekly)',
        used: rawQuotas.gemini_weekly.used || 0,
        total: rawQuotas.gemini_weekly.total || 1000,
        remainingPercentage: Math.round(rawQuotas.gemini_weekly.remainingPercentage ?? 100),
        resetAt: rawQuotas.gemini_weekly.resetAt,
        resetCountdown: formatCountdown(rawQuotas.gemini_weekly.resetAt)
      } : null,
      claude_gpt_weekly: rawQuotas.claude_gpt_weekly ? {
        label: 'Claude & GPT (Weekly)',
        used: rawQuotas.claude_gpt_weekly.used || 0,
        total: rawQuotas.claude_gpt_weekly.total || 1000,
        remainingPercentage: Math.round(rawQuotas.claude_gpt_weekly.remainingPercentage ?? 0),
        resetAt: rawQuotas.claude_gpt_weekly.resetAt,
        resetCountdown: formatCountdown(rawQuotas.claude_gpt_weekly.resetAt)
      } : null
    }

    _quotaMemoryCache.set(accountId, { fetchedAt: Date.now(), quotas: normalized })
    return normalized
  } catch {
    return cached?.quotas || null
  }
}

/**
 * Standard list of OAuth providers matching Reference Image 1
 */
const KNOWN_OAUTH_PROVIDERS = [
  { id: 'antigravity', name: 'Antigravity', subtitle: 'Google Accounts', icon: 'antigravity' },
  { id: 'gemini-cli', name: 'Gemini CLI', subtitle: 'Google Cloud Code Assist', icon: 'gemini' },
  { id: 'claude-code', name: 'Claude Code', subtitle: 'Anthropic OAuth', icon: 'claude' },
  { id: 'codex', name: 'OpenAI Codex', subtitle: 'OpenAI OAuth', icon: 'openai' },
  { id: 'qoder', name: 'Qoder', subtitle: 'Qoder Cloud', icon: 'qoder' },
  { id: 'qoder-cn', name: 'Qoder CN', subtitle: 'Qoder China', icon: 'qoder' },
  { id: 'github-copilot', name: 'GitHub Copilot', subtitle: 'GitHub Code', icon: 'copilot' },
  { id: 'cursor', name: 'Cursor IDE', subtitle: 'Cursor AI', icon: 'cursor' },
  { id: 'kilo-code', name: 'Kilo Code', subtitle: 'Kilo AI', icon: 'kilo' },
  { id: 'cline', name: 'Cline', subtitle: 'Cline Assistant', icon: 'cline' },
  { id: 'minimax-code', name: 'MiniMax Code', subtitle: 'MiniMax China', icon: 'minimax' },
  { id: 'minimax-global', name: 'MiniMax Code (Global)', subtitle: 'MiniMax International', icon: 'minimax' },
  { id: 'clinepass', name: 'ClinePass', subtitle: 'ClinePass Gateway', icon: 'clinepass' },
  { id: 'codebuddy', name: 'CodeBuddy', subtitle: 'CodeBuddy AI', icon: 'codebuddy' },
  { id: 'codebuddy-cn', name: 'CodeBuddy CN', subtitle: 'CodeBuddy China', icon: 'codebuddy' },
  { id: 'muse', name: 'Muse (Meta Model API)', subtitle: 'Meta Platform', icon: 'muse' },
  { id: 'zai-glm', name: 'Zai GLM Coding', subtitle: 'GLM 4', icon: 'glm' },
  { id: 'kimi', name: 'Kimi', subtitle: 'Moonshot AI', icon: 'kimi' },
  { id: 'grok-cli', name: 'Grok CLI (Grok Build)', subtitle: 'xAI Build', icon: 'grok' },
  { id: 'xai', name: 'xAI (Grok)', subtitle: 'xAI Direct', icon: 'xai' },
  { id: 'xiaomi-mimo', name: 'Xiaomi MiMo', subtitle: 'Xiaomi Platform', icon: 'mimo' },
  { id: 'zed', name: 'Zed', subtitle: 'Zed AI Cloud', icon: 'zed' }
]

/**
 * Read 9router full status: DB data, accounts, quotas, keys, tokens, analytics and server health.
 */
export async function getNineRouterFullStatus(options = {}) {
  const isAlive = await isNineRouterAlive()
  const db = getDb()
  const authToken = getNineRouterAuthToken()
  const forceRefresh = options.forceRefresh === true

  if (!db) {
    return {
      success: true,
      installed: fs.existsSync(NINEROUTER_BIN),
      dbExists: false,
      isAlive,
      endpoint: NINEROUTER_ORIGIN,
      accounts: [],
      apiKeys: [],
      tokenSummary: { totalRequests: 0, promptTokens: 0, completionTokens: 0, totalTokens: 0, cachedTokens: 0, totalCost: 0 },
      recentRequests: [],
      customProviders: [],
      oauthProviders: KNOWN_OAUTH_PROVIDERS.map(p => ({ ...p, connectedCount: 0 }))
    }
  }

  try {
    // 1. Fetch provider connections
    const connectionsStmt = db.prepare(`
      SELECT id, provider, authType, name, email, priority, isActive, data, createdAt, updatedAt 
      FROM providerConnections 
      ORDER BY priority ASC, createdAt ASC
    `)
    const rawAccounts = connectionsStmt.all()

    // Query quotas in parallel for Antigravity accounts (up to 15 concurrent)
    const accountsWithQuotas = await Promise.all(rawAccounts.map(async acc => {
      const isAntigravity = acc.provider === 'antigravity' || acc.provider.includes('gemini') || acc.provider.includes('google')
      let quotas = null
      if (isAntigravity && isAlive && authToken) {
        quotas = await fetchAccountQuota(acc.id, authToken, forceRefresh)
      } else if (isAntigravity) {
        quotas = _quotaMemoryCache.get(acc.id)?.quotas || null
      }

      // Inspect stored connection metadata for VALIDATION_REQUIRED vs ToS disabled
      let accountState = acc.isActive === 1 ? 'healthy' : 'disabled'
      let validationUrl = null
      if (acc.data) {
        try {
          const parsedMeta = parseProvider403Metadata(typeof acc.data === 'string' ? acc.data : JSON.stringify(acc.data))
          if (parsedMeta.isValidationRequired) {
            accountState = 'validation_required'
            validationUrl = parsedMeta.validationUrl
          } else if (parsedMeta.isTosDisabled) {
            accountState = 'tos_disabled'
          }
        } catch {}
      }

      // Check if account has empty quotas
      const geminiRemain = quotas?.gemini_session?.remainingPercentage ?? 100
      const weeklyRemain = quotas?.gemini_weekly?.remainingPercentage ?? 100
      const isEmpty = geminiRemain === 0 && weeklyRemain === 0

      return {
        id: acc.id,
        provider: acc.provider,
        authType: acc.authType,
        name: acc.name || acc.email || 'Gemini Account',
        email: acc.email || acc.name || '',
        priority: acc.priority || 1,
        isActive: acc.isActive === 1,
        isGemini: isAntigravity,
        isEmpty,
        accountState,
        validationUrl,
        quotas,
        updatedAt: acc.updatedAt
      }
    }))

    // 2. Fetch API keys
    const apiKeysStmt = db.prepare(`SELECT id, key, name, isActive, createdAt FROM apiKeys ORDER BY createdAt DESC`)
    const apiKeys = apiKeysStmt.all().map(k => ({
      id: k.id,
      name: k.name || 'Default Key',
      keyPreview: k.key ? `${k.key.slice(0, 10)}...${k.key.slice(-6)}` : '',
      rawKey: k.key,
      isActive: k.isActive === 1
    }))

    // 3. Fetch token summary & usage
    const summaryStmt = db.prepare(`
      SELECT 
        COUNT(*) as totalRequests,
        COALESCE(SUM(promptTokens), 0) as promptTokens,
        COALESCE(SUM(completionTokens), 0) as completionTokens,
        COALESCE(SUM(json_extract(tokens, '$.cached_tokens')), 0) as cachedTokens,
        COALESCE(SUM(json_extract(tokens, '$.reasoning_tokens')), 0) as reasoningTokens,
        COALESCE(SUM(cost), 0) as totalCost
      FROM usageHistory
    `)
    const summaryRow = summaryStmt.get() || {}
    const promptTokens = Number(summaryRow.promptTokens || 0)
    const completionTokens = Number(summaryRow.completionTokens || 0)
    const cachedTokens = Number(summaryRow.cachedTokens || 0)
    const reasoningTokens = Number(summaryRow.reasoningTokens || 0)
    const totalTokens = promptTokens + completionTokens

    // 4. Fetch recent requests (last 25)
    const recentStmt = db.prepare(`
      SELECT id, timestamp, provider, model, connectionId, promptTokens, completionTokens, tokens, cost, status
      FROM usageHistory
      ORDER BY id DESC
      LIMIT 25
    `)
    const recentRequests = recentStmt.all().map(r => {
      let parsedTokens = {}
      try { parsedTokens = r.tokens ? JSON.parse(r.tokens) : {} } catch {}
      return {
        id: r.id,
        timestamp: r.timestamp,
        timeAgo: formatTimeAgo(r.timestamp),
        provider: r.provider,
        model: (r.model || 'gemini-3.8-flash').replace(/^ag\//, ''),
        connectionId: r.connectionId,
        promptTokens: r.promptTokens || 0,
        completionTokens: r.completionTokens || 0,
        cachedTokens: Number(parsedTokens.cached_tokens || 0),
        reasoningTokens: Number(parsedTokens.reasoning_tokens || 0),
        totalTokens: (r.promptTokens || 0) + (r.completionTokens || 0),
        cost: r.cost || 0,
        status: r.status || 'ok'
      }
    })

    // 5. Build provider counts matching Reference Image 1
    const antigravityCount = accountsWithQuotas.filter(a => a.isGemini).length
    const oauthProviders = KNOWN_OAUTH_PROVIDERS.map(p => {
      let connectedCount = 0
      if (p.id === 'antigravity') connectedCount = antigravityCount
      else connectedCount = accountsWithQuotas.filter(a => a.provider === p.id).length
      return { ...p, connectedCount }
    })

    // 6. Custom providers (OpenAI / Anthropic compatible)
    const customProviders = [
      {
        id: 'claude-custom',
        name: 'claude',
        type: 'anthropic-compatible',
        connectedCount: accountsWithQuotas.filter(a => a.provider.startsWith('anthropic')).length || 1,
        capabilities: ['Messages', 'Chat']
      }
    ]

    const activeKey = apiKeys.find(k => k.isActive)?.key || process.env.NINEROUTER_API_KEY
    const [availableModels, cliProxyAlive] = await Promise.all([
      isAlive ? discoverNineRouterModels({ apiKey: activeKey, forceRefresh }) : Promise.resolve(DEFAULT_NINEROUTER_MODELS),
      isCliProxyAlive()
    ])

    return {
      success: true,
      installed: true,
      dbExists: true,
      isAlive,
      endpoint: NINEROUTER_ORIGIN,
      cliProxy: {
        isAlive: cliProxyAlive,
        endpoint: CLIPROXY_ORIGIN
      },
      accounts: accountsWithQuotas,
      apiKeys,
      availableModels,
      tokenSummary: {
        totalRequests: Number(summaryRow.totalRequests || 0),
        promptTokens,
        completionTokens,
        cachedTokens,
        reasoningTokens,
        totalTokens,
        totalCost: Number(summaryRow.totalCost || 0)
      },
      recentRequests,
      customProviders,
      oauthProviders
    }
  } catch (err) {
    return {
      success: true,
      installed: true,
      dbExists: true,
      isAlive,
      endpoint: NINEROUTER_ORIGIN,
      error: err.message,
      accounts: [],
      apiKeys: [],
      tokenSummary: { totalRequests: 0, promptTokens: 0, completionTokens: 0, cachedTokens: 0, totalTokens: 0, totalCost: 0 },
      recentRequests: [],
      customProviders: [],
      oauthProviders: KNOWN_OAUTH_PROVIDERS.map(p => ({ ...p, connectedCount: 0 }))
    }
  }
}

/**
 * Toggle account active status in 9router sqlite DB.
 */
export function toggleNineRouterAccount(accountId, isActive) {
  const db = getDb()
  if (!db) throw new Error('9router database not found.')
  const stmt = db.prepare(`UPDATE providerConnections SET isActive = ?, updatedAt = ? WHERE id = ?`)
  stmt.run(isActive ? 1 : 0, new Date().toISOString(), accountId)
  return { success: true, accountId, isActive }
}

/**
 * Batch actions on accounts:
 * - turnOffEmpty: turn off accounts with depleted quotas
 * - turnOnAvailable: turn on accounts with available quota
 * - delete: remove an account
 * - rename: update account label
 */
export async function batchAccountAction({ action, accountId, newName }) {
  const db = getDb()
  if (!db) throw new Error('9router database not found.')

  if (action === 'turnOffEmpty') {
    const accounts = db.prepare(`SELECT id FROM providerConnections WHERE provider = 'antigravity'`).all()
    let count = 0
    for (const acc of accounts) {
      const q = _quotaMemoryCache.get(acc.id)?.quotas
      const geminiRemain = q?.gemini_session?.remainingPercentage ?? 100
      const weeklyRemain = q?.gemini_weekly?.remainingPercentage ?? 100
      if (geminiRemain === 0 && weeklyRemain === 0) {
        db.prepare(`UPDATE providerConnections SET isActive = 0, updatedAt = ? WHERE id = ?`).run(new Date().toISOString(), acc.id)
        count++
      }
    }
    return { success: true, action, updatedCount: count }
  }

  if (action === 'turnOnAvailable') {
    const accounts = db.prepare(`SELECT id FROM providerConnections WHERE provider = 'antigravity'`).all()
    let count = 0
    for (const acc of accounts) {
      const q = _quotaMemoryCache.get(acc.id)?.quotas
      const geminiRemain = q?.gemini_session?.remainingPercentage ?? 100
      if (geminiRemain > 0) {
        db.prepare(`UPDATE providerConnections SET isActive = 1, updatedAt = ? WHERE id = ?`).run(new Date().toISOString(), acc.id)
        count++
      }
    }
    return { success: true, action, updatedCount: count }
  }

  if (action === 'delete') {
    if (!accountId) throw new Error('Account ID is required for delete.')
    db.prepare(`DELETE FROM providerConnections WHERE id = ?`).run(accountId)
    _quotaMemoryCache.delete(accountId)
    return { success: true, action, accountId }
  }

  if (action === 'rename') {
    if (!accountId || !newName) throw new Error('Account ID and new name are required.')
    db.prepare(`UPDATE providerConnections SET name = ?, updatedAt = ? WHERE id = ?`).run(newName.trim(), new Date().toISOString(), accountId)
    return { success: true, action, accountId, newName }
  }

  throw new Error(`Unknown batch action: ${action}`)
}

/**
 * Get Google OAuth authorization URL for Antigravity directly from 9router.
 */
export async function getGoogleAuthUrl(provider = 'antigravity') {
  const safeProvider = /^[a-z0-9-]+$/i.test(String(provider || '')) ? String(provider) : 'antigravity'
  const authToken = getNineRouterAuthToken()
  if (!authToken) {
    throw new Error('9Router JWT secret missing. Ensure 9Router is installed.')
  }
  const res = await fetch(`http://127.0.0.1:${NINEROUTER_PORT}/api/oauth/${safeProvider}/authorize`, {
    headers: { Cookie: `auth_token=${authToken}` },
    signal: AbortSignal.timeout(6000)
  })
  if (!res.ok) {
    throw new Error(`Failed to initiate Google OAuth (${safeProvider}): HTTP ${res.status}`)
  }
  const json = await res.json()

  // Track session and activate port 8080 callback server
  if (json.state) {
    _pendingOAuth.set(json.state, {
      provider: safeProvider,
      codeVerifier: json.codeVerifier,
      redirectUri: json.redirectUri || 'http://localhost:8080/callback',
      createdAt: Date.now()
    })
  }
  ensureOAuthCallbackServer()

  return {
    success: true,
    authUrl: json.authUrl,
    state: json.state,
    codeVerifier: json.codeVerifier,
    redirectUri: json.redirectUri
  }
}

/**
 * Auto-sync 9router configuration into Samleng's .env.local file.
 */
export function getNineRouterApiKeys(env = process.env) {
  const keys = []
  const db = getDb()
  if (db) {
    try {
      const rows = db.prepare(`SELECT key FROM apiKeys WHERE isActive = 1 ORDER BY createdAt ASC`).all()
      for (const r of rows) if (r?.key) keys.push(r.key)
    } catch {}
  }
  const rawEnv = env.NINEROUTER_API_KEYS || env.NINEROUTER_API_KEY || ''
  for (const k of rawEnv.split(/[\n,]/).map(s => s.trim()).filter(Boolean)) {
    if (!keys.includes(k)) keys.push(k)
  }
  return keys
}

export function syncNineRouterWithSamleng(envPath, env = process.env) {
  const db = getDb()
  if (!db) throw new Error('9router database not found.')
  const keyRow = db.prepare(`SELECT key FROM apiKeys WHERE isActive = 1 ORDER BY createdAt ASC LIMIT 1`).get()
  const apiKey = keyRow?.key || env.NINEROUTER_API_KEY
  if (!apiKey) throw new Error('No active 9router API key found in 9router database.')

  const model = env.NINEROUTER_MODEL || 'ag/gemini-4-hydrogen-low'
  writeEnvironment(envPath, {
    TEXT_PROVIDER: '9router',
    NINEROUTER_API_KEY: apiKey,
    NINEROUTER_MODEL: model
  }, env)

  return { success: true, apiKeyPreview: `${apiKey.slice(0, 10)}...`, model }
}

/**
 * Check token & ping router: Send a live verification prompt through 9router and measure latency and tokens.
 */
const DEFAULT_NINEROUTER_MODELS = [
  'ag/gemini-4-hydrogen-low',
  'ag/gemini-4-hydrogen',
  'ag/gemini-4-hydrogen-medium'
]
let discoveredModelsCache = { fetchedAt: 0, models: DEFAULT_NINEROUTER_MODELS }

/**
 * Discover live models exposed by 9router /v1/models (cached 60s), prioritizing working ag/* Flash/Hydrogen variants.
 */
export async function discoverNineRouterModels({ apiKey, fetchImpl = fetch, forceRefresh = false } = {}) {
  const now = Date.now()
  if (!forceRefresh && now - discoveredModelsCache.fetchedAt < 60_000 && discoveredModelsCache.models.length > 0) {
    return discoveredModelsCache.models
  }
  const key = apiKey || process.env.NINEROUTER_API_KEY
  if (!key) return DEFAULT_NINEROUTER_MODELS
  try {
    const res = await fetchImpl(`${NINEROUTER_ORIGIN}/v1/models`, {
      headers: { Authorization: `Bearer ${key}` },
      signal: AbortSignal.timeout(3000)
    })
    if (!res.ok) return discoveredModelsCache.models
    const payload = await res.json().catch(() => null)
    const rawIds = Array.isArray(payload?.data) ? payload.data.map(m => m?.id).filter(Boolean) : []
    const geminiIds = rawIds.filter(id => /^(?:ag|gc|gweb)\/.*gemini/i.test(id))
    const prioritized = [...new Set([
      ...DEFAULT_NINEROUTER_MODELS.filter(id => geminiIds.includes(id)),
      ...geminiIds.filter(id => /^ag\/.*(?:hydrogen|flash)/i.test(id)),
      ...geminiIds.filter(id => /^gc\//i.test(id)),
      ...geminiIds
    ])]
    const finalList = prioritized.length > 0 ? prioritized : DEFAULT_NINEROUTER_MODELS
    discoveredModelsCache = { fetchedAt: now, models: finalList }
    return finalList
  } catch {
    return discoveredModelsCache.models
  }
}

export async function checkTokenRoute(options = {}) {
  const db = getDb()
  let apiKey = options.apiKey || process.env.NINEROUTER_API_KEY
  if (!apiKey && db) {
    const row = db.prepare(`SELECT key FROM apiKeys WHERE isActive = 1 ORDER BY createdAt ASC LIMIT 1`).get()
    apiKey = row?.key
  }
  if (!apiKey) throw new Error('Configure or sync 9router API key first.')

  const model = options.model || process.env.NINEROUTER_MODEL || 'ag/gemini-4-hydrogen-low'
  const prompt = options.prompt || 'Return exactly {"status":"ready","tokenPing":true} as the requested result.'
  const started = Date.now()

  let result
  try {
    result = await generateText({
      provider: '9router',
      apiKey,
      model,
      prompt,
      schema: {
        type: 'object',
        properties: {
          status: { type: 'string' },
          tokenPing: { type: 'boolean' }
        },
        required: ['status', 'tokenPing'],
        additionalProperties: false
      },
      temperature: 0,
      maxTokens: options.maxTokens || 128,
      timeoutMs: options.timeoutMs || 30000,
      ...(options.allowProviderFallback === false ? { allowProviderFallback: false } : {})
    })
  } catch (err) {
    const latencyMs = Date.now() - started
    if (err?.isValidationRequired || err?.providerStatus === 403) {
      return {
        success: false,
        latencyMs,
        model,
        provider: '9router',
        accountState: err.isValidationRequired ? 'validation_required' : 'tos_disabled',
        validationUrl: err.validationUrl || null,
        error: err.message
      }
    }
    throw err
  }

  const latencyMs = Date.now() - started

  // Fetch the latest usage history record to identify the exact routed account
  let routedAccount = null
  if (db) {
    try {
      const latestUsage = db.prepare(`
        SELECT u.id, u.connectionId, u.provider, u.promptTokens, u.completionTokens, u.cost,
               c.name as accountName, c.email as accountEmail
        FROM usageHistory u
        LEFT JOIN providerConnections c ON u.connectionId = c.id
        ORDER BY u.id DESC
        LIMIT 1
      `).get()
      if (latestUsage) {
        routedAccount = {
          connectionId: latestUsage.connectionId,
          email: latestUsage.accountEmail || latestUsage.accountName || 'Active Account',
          promptTokens: latestUsage.promptTokens,
          completionTokens: latestUsage.completionTokens,
          cost: latestUsage.cost
        }
      }
    } catch {}
  }

  return {
    success: true,
    latencyMs,
    model,
    provider: '9router',
    routedAccount,
    data: result.data,
    evidence: result.evidence
  }
}

/**
 * Probe Antigravity accounts with real inference turns to distinguish
 * healthy vs VALIDATION_REQUIRED (403 + validation_url) vs ToS disabled.
 * Restores original active flags in a finally block unless disableDead is true.
 */
export async function probeNineRouterAccounts(options = {}) {
  const db = getDb()
  if (!db) throw new Error('9router database not found.')
  const rows = db.prepare(`
    SELECT id, email, name, isActive, data
    FROM providerConnections
    WHERE provider = 'antigravity'
    ORDER BY priority ASC, createdAt ASC
  `).all()

  if (!rows.length) {
    return { success: true, checkedCount: 0, healthyCount: 0, validationRequiredCount: 0, tosDisabledCount: 0, results: [] }
  }

  const originalActive = new Map(rows.map(r => [r.id, r.isActive === 1 ? 1 : 0]))
  const results = []
  const nowIso = () => new Date().toISOString()

  try {
    for (const acc of rows) {
      if (options.testEach !== false) {
        // Isolate single account for deterministic real-turn health check
        db.prepare(`UPDATE providerConnections SET isActive = CASE WHEN id = ? THEN 1 ELSE 0 END, updatedAt = ? WHERE provider = 'antigravity'`).run(acc.id, nowIso())
      }
      let check
      try {
        check = await checkTokenRoute({ model: options.model, maxTokens: 32, timeoutMs: 20000, allowProviderFallback: false })
      } catch (err) {
        check = {
          success: false,
          accountState: err?.isValidationRequired ? 'validation_required' : (err?.providerStatus === 403 ? 'tos_disabled' : 'error'),
          validationUrl: err?.validationUrl || null,
          error: err?.message || 'Probe failed'
        }
      }
      const accountState = check.success ? 'healthy' : (check.accountState || 'error')
      results.push({
        id: acc.id,
        email: acc.email || acc.name || acc.id,
        accountState,
        validationUrl: check.validationUrl || null,
        latencyMs: check.latencyMs || null,
        error: check.success ? null : check.error
      })
    }
  } finally {
    const restoreStmt = db.prepare(`UPDATE providerConnections SET isActive = ?, updatedAt = ? WHERE id = ?`)
    const ts = nowIso()
    for (const [id, wasActive] of originalActive.entries()) {
      const probed = results.find(r => r.id === id)
      const nextActive = (options.disableDead && probed?.accountState === 'tos_disabled') ? 0 : wasActive
      restoreStmt.run(nextActive, ts, id)
    }
  }

  return {
    success: true,
    checkedCount: results.length,
    healthyCount: results.filter(r => r.accountState === 'healthy').length,
    validationRequiredCount: results.filter(r => r.accountState === 'validation_required').length,
    tosDisabledCount: results.filter(r => r.accountState === 'tos_disabled').length,
    results
  }
}

/**
 * Launch 9router background process if not already running.
 * Uses a single-flight lock so concurrent callers never spawn duplicate processes,
 * and reports `{ success: false }` if the configured port does not become reachable in time.
 */
export async function startNineRouterProcess(options = {}) {
  const {
    isAliveImpl = isNineRouterAlive,
    spawnImpl = spawn,
    pollIntervalMs = 700,
    maxAttempts = 30
  } = options

  if (await isAliveImpl(500)) return { success: true, alreadyRunning: true }
  if (_startPromise) return _startPromise

  _startPromise = (async () => {
    const routerPort = String(options.port || NINEROUTER_PORT)
    const useGo = fs.existsSync(NINEROUTER_GO_BIN)
    const binPath = useGo ? NINEROUTER_GO_BIN : (fs.existsSync(NINEROUTER_BIN) ? NINEROUTER_BIN : '9router')
    const args = useGo ? ['--rtk=false', 'serve'] : ['--tray', '--skip-update', '-p', routerPort]
    try {
      _childProcess = spawnImpl(binPath, args, {
        detached: true,
        stdio: 'ignore',
        env: { ...process.env, PORT: routerPort, DATA_DIR: NINEROUTER_HOME, RTK_ENABLED: 'false' }
      })
      _childProcess?.unref?.()
      for (let i = 0; i < maxAttempts; i++) {
        await new Promise(r => setTimeout(r, pollIntervalMs))
        if (await isAliveImpl(600)) {
          return { success: true, started: true }
        }
      }
      return {
        success: false,
        started: false,
        error: '9Router process spawned, but http://127.0.0.1:${NINEROUTER_PORT}/v1 did not become reachable in time.'
      }
    } catch (err) {
      throw new Error(`Failed to start 9router: ${err.message}`)
    } finally {
      _startPromise = null
    }
  })()

  return _startPromise
}
