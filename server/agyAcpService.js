import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'
import { spawn } from 'node:child_process'

const DEFAULT_AGY_PATHS = [
  process.env.AGY_BIN,
  path.join(os.homedir(), '.local', 'bin', 'agy'),
  '/usr/local/bin/agy',
  '/opt/homebrew/bin/agy'
].filter(Boolean)

export function resolveAgyBinary() {
  for (const candidate of DEFAULT_AGY_PATHS) {
    try {
      if (fs.existsSync(candidate)) return candidate
    } catch {}
  }
  return 'agy'
}

export function isAgyAcpAvailable() {
  return DEFAULT_AGY_PATHS.some(p => {
    try { return fs.existsSync(p) } catch { return false }
  })
}

/**
 * Run a single-turn JSON-RPC request against the official `agy acp --stdio` server.
 * Avoids third-party OAuth replay by delegating execution to Google's signed `agy` binary.
 */
export async function generateAgyAcpText({
  model = 'gemini-3.8-flash',
  prompt,
  systemPrompt = '',
  schema = null,
  timeoutMs = 45000,
  signal,
  spawnImpl = spawn
}) {
  const bin = resolveAgyBinary()
  const schemaHint = schema ? `The result must match this JSON schema: ${JSON.stringify(schema)}` : ''
  const sysBlock = [
    systemPrompt,
    `Return ONLY a valid JSON object with exactly one property "result" containing the requested output. ${schemaHint}`
  ].filter(Boolean).join('\n\n')
  const fullPrompt = `${sysBlock}\n\n${prompt}`

  return new Promise((resolve, reject) => {
    const child = spawnImpl(bin, ['acp', '--stdio'], {
      stdio: ['pipe', 'pipe', 'pipe'],
      env: process.env
    })

    let settled = false
    let nextId = 1
    let buffer = ''
    let stderrBuf = ''
    let sessionId = null
    let collectedText = ''
    const pending = new Map()

    const cleanup = () => {
      clearTimeout(timer)
      signal?.removeEventListener('abort', onAbort)
      try {
        if (!child.killed) child.kill('SIGTERM')
      } catch {}
    }

    const fail = (err) => {
      if (settled) return
      settled = true
      cleanup()
      reject(err instanceof Error ? err : new Error(String(err)))
    }

    const succeed = (val) => {
      if (settled) return
      settled = true
      cleanup()
      resolve(val)
    }

    const onAbort = () => fail(signal?.reason || new Error('ACP request aborted'))
    if (signal?.aborted) return onAbort()
    signal?.addEventListener('abort', onAbort, { once: true })

    const timer = setTimeout(() => {
      fail(new Error(`agy acp timed out after ${timeoutMs}ms`))
    }, timeoutMs)

    const sendRpc = (method, params) => new Promise((res, rej) => {
      const id = nextId++
      pending.set(id, { res, rej })
      const line = JSON.stringify({ jsonrpc: '2.0', id, method, params }) + '\n'
      try {
        child.stdin.write(line)
      } catch (err) {
        pending.delete(id)
        rej(err)
      }
    })

    child.stderr?.on('data', chunk => {
      stderrBuf += chunk.toString('utf8')
      if (stderrBuf.length > 2000) stderrBuf = stderrBuf.slice(-2000)
    })

    child.on('error', err => fail(new Error(`Failed to start agy acp (${bin}): ${err.message}`)))
    child.on('exit', (code) => {
      if (!settled) {
        fail(new Error(`agy acp exited prematurely (code ${code})${stderrBuf ? `: ${stderrBuf.trim().slice(0, 180)}` : ''}`))
      }
    })

    child.stdout?.on('data', chunk => {
      buffer += chunk.toString('utf8')
      let nl = buffer.indexOf('\n')
      while (nl !== -1) {
        const line = buffer.slice(0, nl).trim()
        buffer = buffer.slice(nl + 1)
        nl = buffer.indexOf('\n')
        if (!line) continue
        let msg
        try { msg = JSON.parse(line) } catch { continue }
        if (msg.id !== undefined && pending.has(msg.id)) {
          const { res, rej } = pending.get(msg.id)
          pending.delete(msg.id)
          if (msg.error) rej(new Error(msg.error.message || JSON.stringify(msg.error)))
          else res(msg.result)
        } else if (msg.method === 'session/update' || msg.method === 'notifications/message') {
          const text = msg.params?.update?.content?.text
            ?? msg.params?.content?.text
            ?? msg.params?.delta?.text
            ?? ''
          if (typeof text === 'string') collectedText += text
        }
      }
    })

    ;(async () => {
      await sendRpc('initialize', {
        protocolVersion: 1,
        clientCapabilities: {},
        clientInfo: { name: 'samleng-studio', version: '1.0.0' }
      })
      const created = await sendRpc('session/new', { cwd: process.cwd(), mcpServers: [] })
      sessionId = created?.sessionId
      if (!sessionId) throw new Error('agy acp did not return a sessionId')
      if (model && model !== 'default') {
        await sendRpc('session/set_model', { sessionId, model }).catch(() => {})
      }
      const promptRes = await sendRpc('session/prompt', {
        sessionId,
        prompt: [{ type: 'text', text: fullPrompt }]
      })
      const finalText = collectedText || promptRes?.outputText || promptRes?.text || ''
      succeed({ text: finalText, sessionId, model })
    })().catch(fail)
  })
}
