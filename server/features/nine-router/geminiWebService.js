import { fileURLToPath } from 'node:url'
import fs from 'node:fs'
import net from 'node:net'
import os from 'node:os'
import path from 'node:path'
import { spawn } from 'node:child_process'

export const GEMINI_WEB_ORIGIN = 'http://127.0.0.1:20131'
export const GEMINI_WEB_BASE_URL = `${GEMINI_WEB_ORIGIN}/v1`
export const GEMINI_WEB_API_KEY = process.env.GEMINI_WEB_API_KEY || 'sk-samleng-gemini-web'

const GEMINI_WEB_BIN = process.env.S3D_GEMINI_WEB_BIN || path.join(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..','..','..'), 'bin', 'gemini-web2api-go')
const GEMINI_WEB_DATA_DIR = path.join(process.env.S3D_NINEROUTER_HOME || path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..','..','..','runtime','9router'), 'gemini-web')
const GEMINI_WEB_DB_PATH = path.join(GEMINI_WEB_DATA_DIR, 'gemini.db')
const GEMINI_WEB_COOKIES_PATH = path.join(GEMINI_WEB_DATA_DIR, 'cookies.json')

let _startPromise = null
let _childProcess = null

function checkTcpPortOpen(host, port, timeoutMs = 400) {
  return new Promise(resolve => {
    const sock = net.createConnection({ host, port })
    const done = ok => {
      sock.destroy()
      resolve(ok)
    }
    sock.setTimeout(timeoutMs)
    sock.once('connect', () => done(true))
    sock.once('timeout', () => done(false))
    sock.once('error', () => done(false))
  })
}

export async function isGeminiWebAlive(timeoutMs = 1500, fetchImpl = fetch) {
  try {
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), timeoutMs)
    const res = await fetchImpl(`${GEMINI_WEB_BASE_URL}/models`, {
      headers: { Authorization: `Bearer ${GEMINI_WEB_API_KEY}` },
      signal: controller.signal
    })
    clearTimeout(timer)
    return res.ok
  } catch {
    return false
  }
}

export function hasGeminiWebCookies(cookiesPath = GEMINI_WEB_COOKIES_PATH) {
  try {
    if (!fs.existsSync(cookiesPath)) return false
    const parsed = JSON.parse(fs.readFileSync(cookiesPath, 'utf8'))
    return Array.isArray(parsed) && parsed.some(c => c?.name === '__Secure-1PSID' && c?.value)
  } catch {
    return false
  }
}

export function isGeminiWebInstalled(binPath = GEMINI_WEB_BIN) {
  return fs.existsSync(binPath)
}

export async function getGeminiWebStatus() {
  const binaryInstalled = fs.existsSync(GEMINI_WEB_BIN)
  const cookiesPresent = hasGeminiWebCookies()
  const running = await isGeminiWebAlive(1000)
  return {
    success: true,
    binaryInstalled,
    binaryPath: GEMINI_WEB_BIN,
    cookiesPresent,
    cookiesPath: GEMINI_WEB_COOKIES_PATH,
    running,
    baseUrl: GEMINI_WEB_BASE_URL,
    defaultModel: cookiesPresent ? 'gemini-4-hydrogen' : 'gemini-3.6-flash'
  }
}

export async function startGeminiWebProcess(options = {}) {
  const {
    isAliveImpl = isGeminiWebAlive,
    spawnImpl = spawn,
    pollIntervalMs = 350,
    maxAttempts = 25
  } = options

  if (await isAliveImpl(800)) return { success: true, alreadyRunning: true }
  if (_startPromise) return _startPromise

  _startPromise = (async () => {
    if (!fs.existsSync(GEMINI_WEB_BIN)) {
      return { success: false, started: false, error: `Binary not found: ${GEMINI_WEB_BIN}` }
    }
    fs.mkdirSync(GEMINI_WEB_DATA_DIR, { recursive: true })
    const args = [
      '-port', '20131',
      '-api-key', GEMINI_WEB_API_KEY,
      '-db', GEMINI_WEB_DB_PATH,
      '-impersonate', 'chrome_146'
    ]
    if (hasGeminiWebCookies()) {
      args.push('-cookie-file', GEMINI_WEB_COOKIES_PATH)
    }
    if (await checkTcpPortOpen('127.0.0.1', 8443)) {
      args.push('-proxy', 'http://127.0.0.1:8443')
    }

    try {
      _childProcess = spawnImpl(GEMINI_WEB_BIN, args, {
        detached: true,
        stdio: 'ignore'
      })
      _childProcess?.unref?.()
      for (let i = 0; i < maxAttempts; i++) {
        await new Promise(r => setTimeout(r, pollIntervalMs))
        if (await isAliveImpl(600)) {
          return { success: true, started: true, hasCookies: hasGeminiWebCookies() }
        }
      }
      return {
        success: false,
        started: false,
        error: 'gemini-web2api-go spawned, but http://127.0.0.1:20131/v1 did not become reachable in time.'
      }
    } catch (err) {
      return { success: false, started: false, error: err.message }
    } finally {
      _startPromise = null
    }
  })()

  return _startPromise
}

export async function refreshGeminiWebCookies({ rootDir, timeoutSec = 180, spawnImpl = spawn } = {}) {
  const scriptPath = path.join(rootDir || process.cwd(), 'scripts', 'gemini_web_cookie_harvester.py')
  const pyBin = fs.existsSync(path.join(rootDir || process.cwd(), '.venv', 'bin', 'python'))
    ? path.join(rootDir || process.cwd(), '.venv', 'bin', 'python')
    : 'python3'

  return new Promise(resolve => {
    const child = spawnImpl(pyBin, [scriptPath, String(timeoutSec)], { stdio: ['ignore', 'pipe', 'pipe'] })
    let out = ''
    let err = ''
    child.stdout?.on('data', d => { out += d.toString() })
    child.stderr?.on('data', d => { err += d.toString() })
    child.on('close', code => {
      if (code === 0 && hasGeminiWebCookies()) {
        resolve({ success: true, cookiesPath: GEMINI_WEB_COOKIES_PATH, output: out.trim() })
      } else {
        resolve({ success: false, error: err.trim() || out.trim() || `Cookie harvester exited with code ${code}` })
      }
    })
  })
}

export function stripGeminiWebUiTags(text) {
  if (typeof text !== 'string' || !text.includes('<TextBox')) return text
  const m = text.match(/<TextBox\b[^>]*\btext="([^"]*)"/)
  if (m && m[1]) return m[1].trim()
  return text
}
