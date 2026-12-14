import assert from 'node:assert/strict'
import test from 'node:test'
import fs from 'node:fs'
import http from 'node:http'
import path from 'node:path'
import os from 'node:os'
import { buildEpisode, randomBuild } from '../core/video/buildEpisodes.js'
import { registerCompleteBuilds } from '../server/features/shorts-generator/completeBuilds.js'

test('every allowed combination has a full continuous 40-second build and distinct script', () => {
  const scripts = new Set()
  for (const kind of ['pool', 'cabin']) {
    for (let variant = 0; variant <= 2; variant++) {
      for (let version = 0; version < 64; version++) {
        const { title, beats } = buildEpisode(kind, variant, version)
        assert.ok(title.length < 60)
        assert.equal(beats[0].start, 0)
        assert.equal(beats.at(-1).end, 40)
        assert.equal(beats.at(-1).stage, 'Replay')
        const stages = beats.map(beat => beat.stage)
        const expected = kind === 'pool'
          ? ['Excavation', 'Foundation', 'Reinforcement', 'Shell', 'Waterproofing', 'Glass', 'Filling', 'Return']
          : ['Footings', 'Beams', 'Joists', 'Frame', 'Roof', 'Interior', 'Glazing', 'Entrance']
        const indexes = expected.map(stage => stages.indexOf(stage))
        assert.ok(indexes.every((n, i) => n >= 0 && (!i || n > indexes[i - 1])))
        for (const [i, beat] of beats.entries()) {
          assert.ok(beat.end > beat.start)
          if (i) assert.equal(beat.start, beats[i - 1].end)
          assert.ok(beat.cards.every(c => c.trim() && c.length <= 24))
        }
        scripts.add(beats.flatMap(beat => beat.cards).join(' '))
      }
    }
  }
  assert.equal(scripts.size, 384)
})

test('Random changes the selected opening and reproduces the complete plan from its stored parameters', () => {
  let prev = buildEpisode('pool')
  for (let i = 0; i < 120; i++) {
    const next = randomBuild(prev, () => i / 120)
    assert.notEqual(prev.title, next.title)
    assert.deepEqual(next, buildEpisode(next.kind, next.variant, next.version))
    prev = next
  }
  for (const key of ['../test', 'constructor', null, 'house']) assert.throws(() => buildEpisode(key))
  for (const n of [-1, 64, 3.2, '1']) assert.throws(() => buildEpisode('pool', 1, n))
})

async function setup(t, run, ok = true) {
  const rootDir = fs.mkdtempSync(path.join(os.tmpdir(), 'shorts-test-'))
  const app = http.createServer()
  registerCompleteBuilds({ middlewares: { use: (route, handler) => {
    assert.equal(route, '/api/shorts-generator/builds')
    app.on('request', handler)
  } } }, {
    rootDir, run, verify: async () => ({ ok, durationSec: 40 }),
    readJson: async req => {
      let body = ''
      for await (const chunk of req) body += chunk
      return JSON.parse(body)
    },
    sendJson: (res, code, body) => { res.writeHead(code); res.end(JSON.stringify(body)) }
  })
  await new Promise(resolve => app.listen(0, '127.0.0.1', resolve))
  t.after(async () => {
    await new Promise(resolve => app.close(resolve))
    fs.rmSync(rootDir, { recursive: true, force: true })
  })
  const get = (query, opts) => fetch('http://127.0.0.1:' + app.address().port + '/' + query, opts)
  const post = (body, headers = {}) => get('', {
    method: 'POST', headers: { 'content-type': 'application/json', ...headers }, body: JSON.stringify(body)
  })
  return { get, post }
}

test('real HTTP endpoints reject invalid plans, prevent duplicate work and support seekable verified downloads', async t => {
  let finish
  const blocked = new Promise(resolve => { finish = resolve })
  const { get, post } = await setup(t, async (rootDir, dir, update) => {
    assert.deepEqual(JSON.parse(fs.readFileSync(path.join(dir, 'plan.json'))), buildEpisode('cabin', 1, 44))
    update(40, 'Rendering')
    await blocked
    for (const file of ['video.mp4', 'sound.json', 'frames.csv', 'captions.srt', 'contact.jpg', 'report.json']) {
      fs.writeFileSync(path.join(dir, file), '{"frames":1200}')
    }
  })
  assert.equal((await post({ kind: '../' })).status, 400)
  assert.equal((await post({ kind: 'pool' }, { origin: 'https://example.com' })).status, 403)
  assert.equal((await get('?id=..')).status, 400)
  const res = await post({ kind: 'cabin', variant: 1, version: 44, output: '/ignored' })
  assert.equal(res.status, 202)
  const { job } = await res.json()
  const query = '?id=' + job.id
  assert.equal((await (await get('')).json()).job.percent, 40)
  assert.equal((await post({ kind: 'pool' })).status, 409)
  assert.equal((await get(query + '&file=video.mp4')).status, 404)
  finish()
  const status = await (await get(query)).json()
  assert.equal(status.job.state, 'done')
  assert.equal(status.job.report.frames, 1200)
  const history = (await (await get('?history=1')).json()).history
  assert.deepEqual(history.map(row => row.id), [job.id])
  assert.equal((await get(query + '&file=../plan.json')).status, 404)
  const video = query + '&file=video.mp4'
  const slice = await get(video, { headers: { range: 'bytes=2-7' } })
  assert.equal(slice.status, 206)
  assert.equal(await slice.text(), 'frames')
  assert.equal((await get(video, { headers: { range: 'bytes=100-' } })).status, 416)
})

test('a failed or incomplete export cannot be marked ready', async t => {
  const { get, post } = await setup(t, async () => {}, false)
  const { job } = await (await post({ kind: 'pool' })).json()
  const state = await (await get('?id=' + job.id)).json()
  assert.equal(state.job.state, 'failed')
  assert.equal((await get('?id=' + job.id + '&file=video.mp4')).status, 404)
})
