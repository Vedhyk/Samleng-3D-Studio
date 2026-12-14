import path from 'node:path'
import {
  getNineRouterFullStatus,
  getGoogleAuthUrl,
  batchAccountAction,
  checkTokenRoute,
  probeNineRouterAccounts,
  toggleNineRouterAccount,
  syncNineRouterWithSamleng,
  startNineRouterProcess
} from '../../nineRouterService.js'
import {
  getGeminiWebStatus,
  startGeminiWebProcess,
  refreshGeminiWebCookies
} from './geminiWebService.js'
import { resolveDefaultTextProvider } from '../../providerConfig.js'

export function registerNineRouterRoutes(server, { rootDir, readJson, sendJson }) {
  server.middlewares.use('/api/9router/status', async (req, res) => {
    if (req.method !== 'GET') return sendJson(res, 405, { success: false, error: 'Method not allowed.' })
    try {
      const urlObj = new URL(req.url, 'http://127.0.0.1:5173')
      const forceRefresh = urlObj.searchParams.get('force') === 'true'
      const status = await getNineRouterFullStatus({ forceRefresh })
      const env = process.env
      const currentTextProvider = resolveDefaultTextProvider(env)
      const isSamlengConnected = currentTextProvider === '9router' && Boolean(env.NINEROUTER_API_KEY)
      sendJson(res, 200, {
        ...status,
        isSamlengConnected,
        currentTextProvider,
        configuredModel: env.NINEROUTER_MODEL || 'ag/gemini-4-hydrogen-low'
      })
    } catch (error) {
      sendJson(res, 500, { success: false, error: error.message })
    }
  })

  server.middlewares.use('/api/9router/google-auth-url', async (req, res) => {
    if (req.method !== 'GET') return sendJson(res, 405, { success: false, error: 'Method not allowed.' })
    try {
      const urlObj = new URL(req.url, 'http://127.0.0.1:5173')
      const provider = urlObj.searchParams.get('provider') || 'antigravity'
      const authData = await getGoogleAuthUrl(provider)
      sendJson(res, 200, authData)
    } catch (error) {
      sendJson(res, 500, { success: false, error: error.message })
    }
  })

  server.middlewares.use('/api/9router/batch-action', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed.' })
    try {
      const body = await readJson(req).catch(() => ({}))
      const result = await batchAccountAction(body)
      sendJson(res, 200, result)
    } catch (error) {
      sendJson(res, 400, { success: false, error: error.message })
    }
  })

  server.middlewares.use('/api/9router/check-token', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed.' })
    try {
      const body = await readJson(req).catch(() => ({}))
      const result = await checkTokenRoute(body)
      sendJson(res, 200, result)
    } catch (error) {
      sendJson(res, 400, { success: false, error: error.message })
    }
  })

  server.middlewares.use('/api/9router/probe-accounts', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed.' })
    try {
      const body = await readJson(req).catch(() => ({}))
      const result = await probeNineRouterAccounts(body)
      sendJson(res, 200, result)
    } catch (error) {
      sendJson(res, 400, { success: false, error: error.message })
    }
  })

  server.middlewares.use('/api/9router/toggle-account', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed.' })
    try {
      const { accountId, isActive } = await readJson(req)
      if (!accountId) throw new Error('Account ID is required.')
      const result = toggleNineRouterAccount(accountId, isActive)
      sendJson(res, 200, result)
    } catch (error) {
      sendJson(res, 400, { success: false, error: error.message })
    }
  })

  server.middlewares.use('/api/9router/sync', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed.' })
    try {
      const result = syncNineRouterWithSamleng(path.join(rootDir, '.env.local'))
      sendJson(res, 200, result)
    } catch (error) {
      sendJson(res, 400, { success: false, error: error.message })
    }
  })

  server.middlewares.use('/api/9router/start', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed.' })
    try {
      const result = await startNineRouterProcess()
      sendJson(res, 200, result)
    } catch (error) {
      sendJson(res, 500, { success: false, error: error.message })
    }
  })

  server.middlewares.use('/api/9router/gemini-web/status', async (req, res) => {
    if (req.method !== 'GET') return sendJson(res, 405, { success: false, error: 'Method not allowed.' })
    try {
      const status = await getGeminiWebStatus()
      sendJson(res, 200, status)
    } catch (error) {
      sendJson(res, 500, { success: false, error: error.message })
    }
  })

  server.middlewares.use('/api/9router/gemini-web/start', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed.' })
    try {
      const result = await startGeminiWebProcess()
      sendJson(res, result.success ? 200 : 500, result)
    } catch (error) {
      sendJson(res, 500, { success: false, error: error.message })
    }
  })

  server.middlewares.use('/api/9router/gemini-web/login', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed.' })
    try {
      const body = await readJson(req).catch(() => ({}))
      const result = await refreshGeminiWebCookies({ rootDir, timeoutSec: Number(body?.timeoutSec) || 180 })
      sendJson(res, result.success ? 200 : 500, result)
    } catch (error) {
      sendJson(res, 500, { success: false, error: error.message })
    }
  })
}
