import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { registerShortsGeneratorRoutes } from './features/shorts-generator/routes.js'
import { getTextConfig, loadProviderEnvironment } from './providerConfig.js'
import { generateText } from './textProvider.js'
import { startNineRouterProcess } from './nineRouterService.js'
import { JobManager } from './jobManager.js'

export const rootDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const MAX_BODY_BYTES = 8 * 1024 * 1024

export function sendJson(res, status, payload) {
  res.statusCode = status
  res.setHeader('Content-Type', 'application/json; charset=utf-8')
  res.setHeader('Cache-Control', 'no-store')
  res.setHeader('X-Content-Type-Options', 'nosniff')
  res.end(JSON.stringify(payload))
}

function isLoopback(req) {
  return ['127.0.0.1', '::1', '::ffff:127.0.0.1'].includes(req.socket?.remoteAddress)
}

export function readJson(req) {
  return new Promise((resolve, reject) => {
    let body = ''
    let bytes = 0
    req.on('data', chunk => {
      bytes += chunk.length
      if (bytes > MAX_BODY_BYTES) { reject(new Error('Request body is too large.')); req.destroy(); return }
      body += chunk
    })
    req.on('end', () => { try { resolve(JSON.parse(body || '{}')) } catch { reject(new Error('Request body must be valid JSON.')) } })
    req.on('error', reject)
  })
}

async function generateAiResponse(data) {
  loadProviderEnvironment(path.join(rootDir, '.env.local'))
  const config = getTextConfig()
  const prompt = typeof data?.prompt === 'string' ? data.prompt.trim() : (typeof data === 'string' ? data.trim() : '')
  if (!prompt || prompt.length > 100000) throw new Error('AI prompt is empty or exceeds the allowed size.')
  if (config.provider === '9router' && process.env.NODE_ENV !== 'test') await startNineRouterProcess().catch(() => {})
  const result = await generateText({ ...config, prompt, allowModelFallback: true, temperature: Number.isFinite(data?.temperature) ? data.temperature : 0.3 })
  return { provider: config.provider, model: result.model, data: result.data }
}

/** Vite plugin that serves the 3D shorts API plus exported media. Local requests only. */
export function studioApiPlugin() {
  return {
    name: 'samleng-3d-studio-api',
    configureServer(server) {
      loadProviderEnvironment(path.join(rootDir, '.env.local'))
      const jobs = new JobManager(path.join(rootDir, 'runtime', 'jobs'))
      server.middlewares.use('/api/', (req, res, next) => {
        if (!isLoopback(req)) return sendJson(res, 403, { success: false, error: 'Local requests only.' })
        const origin = req.headers.origin
        if (origin) {
          try {
            const url = new URL(origin)
            const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname) && url.host === req.headers.host
            if (!local) return sendJson(res, 403, { success: false, error: 'Cross-origin requests blocked.' })
          } catch { return sendJson(res, 403, { success: false, error: 'Invalid request origin.' }) }
        }
        next()
      })
      registerShortsGeneratorRoutes(server, { rootDir, readJson, sendJson, generateAiResponse, jobs })
      fs.mkdirSync(path.join(rootDir, 'promo-video', 'export'), { recursive: true })
    }
  }
}
