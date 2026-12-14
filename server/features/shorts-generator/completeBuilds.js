import { spawn } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import { createInterface } from 'node:readline'
import { buildEpisode } from '../../../core/video/buildEpisodes.js'
import { verifyRenderedShort } from './finishAndQa.js'

const types = new Map([
  ['video.mp4', 'video/mp4'], ['captions.srt', 'application/x-subrip'],
  ['report.json', 'application/json'], ['plan.json', 'application/json'],
  ['contact.jpg', 'image/jpeg'], ['frames.csv', 'text/csv'], ['sound.json', 'application/json']
])

function render(rootDir, folder, update) {
  return new Promise((resolve, reject) => {
    const interpreter = path.join(rootDir, '.venv/bin/python')
    const child = spawn(fs.existsSync(interpreter) ? interpreter : 'python3',
      ['scripts/shorts_3d/complete_build.py', folder], {
        cwd: rootDir, detached: process.platform !== 'win32', stdio: ['ignore', 'pipe', 'pipe'],
        env: { ...process.env, PATH: process.env.PATH + ':/opt/homebrew/bin:/usr/local/bin' }
      })
    let errors = ''
    const timeout = setTimeout(() => {
      errors = 'Rendering exceeded 90 minutes. Check Blender and available memory.'
      if (!child.pid || child.exitCode !== null) return
      if (process.platform === 'win32') child.kill('SIGTERM')
      else {
        try { process.kill(-child.pid, 'SIGTERM') }
        catch (error) { if (error.code !== 'ESRCH') child.kill('SIGTERM') }
      }
    }, 90 * 60 * 1000)
    child.stderr.on('data', chunk => { errors = (errors + chunk).slice(-2500) })
    createInterface({ input: child.stdout }).on('line', line => {
      const match = /^(\d+)\|(.+)$/.exec(line)
      if (match) update(Number(match[1]), match[2])
    })
    child.once('error', reject)
    child.once('close', code => {
      clearTimeout(timeout)
      if (code === 0) resolve()
      else reject(new Error(errors.trim().split('\n').at(-1) || 'The local renderer stopped.'))
    })
  })
}

const idPattern = /^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/

function recentBuilds(base) {
  if (!fs.existsSync(base)) return []
  const items = []
  for (const id of fs.readdirSync(base)) {
    if (!idPattern.test(id)) continue
    try {
      const folder = path.join(base, id)
      const job = JSON.parse(fs.readFileSync(path.join(folder, 'status.json'), 'utf8'))
      if (job.state !== 'done' || job.id !== id) continue
      buildEpisode(job.kind, job.variant, job.version)
      items.push({ ...job, finished: fs.statSync(path.join(folder, 'video.mp4')).mtimeMs })
    } catch { /* A removed or incomplete export is not part of history. */ }
  }
  return items.sort((a, b) => b.finished - a.finished).slice(0, 8)
}

function serveFile(req, res, file, name) {
  const size = fs.statSync(file).size
  let start = 0
  let end = size - 1
  res.setHeader('Content-Type', types.get(name))
  res.setHeader('Accept-Ranges', 'bytes')
  if (req.headers.range) {
    const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range)
    if (m) {
      start = m[1] ? Number(m[1]) : Math.max(0, size - Number(m[2]))
      if (m[1] && m[2]) end = Math.min(end, Number(m[2]))
    }
    if (!m || start > end) {
      res.writeHead(416, { 'Content-Range': 'bytes */' + size })
      return res.end()
    }
    res.statusCode = 206
    res.setHeader('Content-Range', `bytes ${start}-${end}/${size}`)
  }
  res.setHeader('Content-Length', end - start + 1)
  if (req.method === 'HEAD') return res.end()
  const stream = fs.createReadStream(file, { start, end })
  stream.on('error', error => res.destroy(error))
  res.on('close', () => stream.destroy())
  stream.pipe(res)
}

export function registerCompleteBuilds(server, { rootDir, readJson, sendJson, run = render, verify = verifyRenderedShort }) {
  const base = path.join(rootDir, 'promo-video/export/complete-builds')
  let active = null
  let accepting = false
  const write = (folder, job) => {
    const tmp = path.join(folder, 'status.tmp')
    fs.writeFileSync(tmp, JSON.stringify(job))
    fs.renameSync(tmp, path.join(folder, 'status.json'))
  }
  async function execute(job, folder) {
    const update = (percent, stage) => {
      Object.assign(job, { percent, stage })
      write(folder, job)
    }
    try {
      await run(rootDir, folder, update)
      const checked = await verify(path.join(folder, 'video.mp4'))
      if (!checked.ok || checked.durationSec !== 40) throw new Error('The final video failed verification.')
      for (const name of types.keys()) {
        if (!fs.statSync(path.join(folder, name)).size) throw new Error('Missing ' + name)
      }
      job.report = JSON.parse(fs.readFileSync(path.join(folder, 'report.json'), 'utf8'))
      job.state = 'done'
      update(100, 'Ready')
    } catch (err) {
      job.state = 'failed'
      update(job.percent, err.message || 'Could not create this episode.')
    } finally {
      active = null
    }
  }
  server.middlewares.use('/api/shorts-generator/builds', async (req, res) => {
    const reply = (code, data) => sendJson(res, code, data)
    const error = (code, message) => reply(code, { success: false, error: message })
    const query = new URL(req.url, 'http://localhost').searchParams
    if (req.method === 'POST') {
      if (!/^application\/json\b/i.test(req.headers['content-type'] || '')) return error(415, 'Expected JSON.')
      if (req.headers.origin && !['http://', 'https://'].some(p => p + req.headers.host === req.headers.origin)) {
        return error(403, 'Open the local studio to start a render.')
      }
      if (accepting || active) return error(409, 'Another episode is rendering. Wait for it to finish.')
      accepting = true
      try {
        const input = await readJson(req)
        const plan = buildEpisode(input.kind, input.variant, input.version)
        const id = randomUUID()
        const folder = path.join(base, id)
        fs.mkdirSync(folder, { recursive: true })
        fs.writeFileSync(path.join(folder, 'plan.json'), JSON.stringify(plan, null, 2))
        const job = { id, kind: plan.kind, variant: plan.variant, version: plan.version, state: 'running', percent: 1, stage: 'Preparing script' }
        write(folder, job)
        active = job
        void execute(job, folder)
        return reply(202, { success: true, job })
      } catch (err) {
        return error(400, err.message)
      } finally {
        accepting = false
      }
    }
    if (!['GET', 'HEAD'].includes(req.method)) return error(405, 'Method not allowed.')
    if (query.get('history') === '1') return reply(200, { success: true, history: recentBuilds(base) })
    const id = query.get('id')
    if (!id) return reply(200, { success: true, job: active })
    if (!idPattern.test(id)) return error(400, 'Invalid render ID.')
    const folder = path.join(base, id)
    try {
      const job = JSON.parse(fs.readFileSync(path.join(folder, 'status.json'), 'utf8'))
      if (job.state === 'running' && active?.id !== id) {
        Object.assign(job, { state: 'failed', stage: 'The worker restarted. Create the episode again.' })
      }
      const file = query.get('file')
      if (!file) return reply(200, { success: true, job })
      if (!types.has(file) || job.state !== 'done') return error(404, 'This export is unavailable.')
      return serveFile(req, res, path.join(folder, file), file)
    } catch {
      return error(404, 'Render not found.')
    }
  })
}
