import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { execFileSync, spawn } from 'node:child_process'

const rootDir = process.cwd()
const goBin = path.join(rootDir, 'server', 'go-edge-tts', 'edge-tts-sidecar')
const python = fs.existsSync(path.join(rootDir, '.venv', 'bin', 'python3'))
  ? path.join(rootDir, '.venv', 'bin', 'python3')
  : 'python3'

test('edge-tts Go sidecar binary serves /health and edge_tts is importable', async () => {
  assert.ok(fs.existsSync(goBin), 'edge-tts-sidecar binary should be built')

  const port = 18769
  const proc = spawn(goBin, ['-addr', `127.0.0.1:${port}`], { stdio: 'ignore' })
  try {
    let health = null
    for (let i = 0; i < 20; i++) {
      try {
        const res = await fetch(`http://127.0.0.1:${port}/health`)
        if (res.ok) {
          health = await res.json()
          break
        }
      } catch {}
      await new Promise(r => setTimeout(r, 50))
    }
    assert.ok(health?.ok, 'Go sidecar /health should return ok: true')
    assert.equal(health.service, 'edge-tts-sidecar')

    const batchRes = await fetch(`http://127.0.0.1:${port}/synthesize-batch`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ items: [], concurrency: 4 })
    })
    assert.equal(batchRes.status, 200)
    const batchJson = await batchRes.json()
    assert.equal(batchJson.ok, true)
    assert.deepEqual(batchJson.results, [])
  } finally {
    proc.kill('SIGTERM')
  }

  const edgeCheck = execFileSync(python, ['-c', 'import edge_tts; print("OK")'], { encoding: 'utf8' })
  assert.equal(edgeCheck.trim(), 'OK')
})
