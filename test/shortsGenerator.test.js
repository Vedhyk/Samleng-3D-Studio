import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import {
  ZACKD_STYLE_SPEC,
  buildCaptionCards,
  serializeMotionPackage,
  snapShotTimings,
  validateShortsBlueprint
} from '../core/video/shortsBlueprint.js'
import { buildDeterministicBlueprint } from '../server/features/shorts-generator/scriptDirector.js'
import { parseEbur128Summary, parseFfmpegSceneCuts } from '../server/features/shorts-generator/referenceAnalyzer.js'
import { buildScultaProp, generateScultaPropDsl } from '../server/features/shorts-generator/propBuilder.js'
import { buildBlenderEeveeScript, buildHyperFramesComposition } from '../server/features/shorts-generator/sceneRenderer.js'
import { registerShortsGeneratorRoutes } from '../server/features/shorts-generator/routes.js'

test('Shorts Generator — Core Blueprint & Style Spec', async (t) => {
  await t.test('English deterministic blueprint meets Zack D. Films >=85/100 fidelity spec', () => {
    const { blueprint, validation } = buildDeterministicBlueprint({
      topic: 'How a Zipper Actually Works',
      language: 'en'
    })
    assert.ok(blueprint.shots.length >= 20, `Expected >=20 shots, got ${blueprint.shots.length}`)
    assert.equal(validation.ok, true)
    assert.ok(validation.fidelityScore >= 85, `Expected fidelity >=85, got ${validation.fidelityScore}`)
    assert.ok(validation.metrics.firstCutSec <= ZACKD_STYLE_SPEC.firstCutSec.max)
  })

  await t.test('Khmer deterministic blueprint normalizes text and produces gapless timings', () => {
    const { blueprint, validation } = buildDeterministicBlueprint({
      topic: 'របៀបដែលខ្សែរ៉ូតដំណើរការ',
      language: 'km'
    })
    assert.equal(blueprint.language, 'km')
    assert.equal(validation.ok, true)
    for (let i = 1; i < blueprint.shots.length; i++) {
      assert.equal(blueprint.shots[i].startSec, blueprint.shots[i - 1].endSec, 'Shots must be gapless')
    }
  })

  await t.test('snapShotTimings clamps durations and builds 2-4 word caption cards', () => {
    const snapped = snapShotTimings([
      { beat: 'hook', narration: 'You want to send a secret note.' },
      { beat: 'twist', narration: 'But there is one flaw.' }
    ])
    assert.equal(snapped[0].startSec, 0)
    assert.equal(snapped[1].startSec, snapped[0].endSec)
    const cards = buildCaptionCards(snapped)
    assert.ok(cards.length >= 3)
    assert.ok(cards.every((c) => c.endSec > c.startSec))
  })

  await t.test('serializeMotionPackage emits VIDEO.md, MOTION.md, and hashed manifest', () => {
    const { blueprint } = buildDeterministicBlueprint({ topic: 'How a Vault Lock Works' })
    const pkg = serializeMotionPackage(blueprint)
    assert.match(pkg.videoMd, /# VIDEO\.md/)
    assert.match(pkg.motionMd, /# MOTION\.md/)
    assert.equal(pkg.manifest.schemaVersion, '0.2')
    assert.equal(pkg.manifest.contentHash.length, 16)
  })

  await t.test('ffmpeg scene cut & ebur128 parsers handle Zack D. Films telemetry', () => {
    const cuts = parseFfmpegSceneCuts('n:1 pts_time:0.10\nn:2 pts_time:2.433\nn:3 pts_time:2.500\nn:4 pts_time:5.100')
    assert.deepEqual(cuts, [2.433, 5.1])
    const loud = parseEbur128Summary('Summary:\n  Integrated loudness:\n    I:         -11.6 LUFS\n  Loudness range:\n    LRA:         2.4 LU')
    assert.equal(loud.integratedLufs, -11.6)
    assert.equal(loud.lraLu, 2.4)
  })
})

test('Shorts Generator — Dual Renderers, Sculta Props & Routes', async (t) => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'samleng-shorts-test-'))
  t.after(() => fs.rmSync(tmpDir, { recursive: true, force: true }))

  await t.test('HyperFrames 2.5D & Blender EEVEE compilers emit complete runnable packages', () => {
    const { blueprint } = buildDeterministicBlueprint({ topic: 'How a Zipper Actually Works' })
    const hfOut = path.join(tmpDir, 'hf')
    const hf = buildHyperFramesComposition(blueprint, hfOut)
    assert.ok(fs.existsSync(hf.htmlPath))
    const html = fs.readFileSync(hf.htmlPath, 'utf8')
    assert.match(html, /data-composition-id=/)
    assert.match(html, /window\.__timelines/)
    assert.match(html, /#1fb5be/)

    const blOut = path.join(tmpDir, 'blender')
    const bl = buildBlenderEeveeScript(blueprint, blOut)
    assert.ok(fs.existsSync(bl.scriptPath))
    const py = fs.readFileSync(bl.scriptPath, 'utf8')
    assert.match(py, /BLENDER_EEVEE_NEXT/)
    assert.match(py, /def _try\(/)
    assert.match(py, /--stills/)
  })

  await t.test('Sculta prop builder writes valid .sculta DSL cleanly', async () => {
    const { dsl } = generateScultaPropDsl({ propName: 'vault_lock', cutaway: true })
    assert.match(dsl, /shell\(0\.08\)/)
    const res = await buildScultaProp({ propName: 'vault_lock', dsl, outDir: path.join(tmpDir, 'props') })
    assert.ok(fs.existsSync(res.dslPath))
  })

  await t.test('Routes register cleanly and handle GET /spec + POST /script + POST /render', async () => {
    const handlers = new Map()
    const mockServer = { middlewares: { use: (route, fn) => handlers.set(route, fn) } }
    const sendJson = (res, status, payload) => { res.statusCode = status; res.payload = payload }
    registerShortsGeneratorRoutes(mockServer, {
      rootDir: tmpDir,
      readJson: async (req) => req.body,
      sendJson,
      generateAiResponse: null,
      jobs: null
    })

    const specRes = {}
    handlers.get('/api/shorts-generator/spec')({ method: 'GET' }, specRes)
    assert.equal(specRes.statusCode, 200)
    assert.equal(specRes.payload.styleSpec.id, ZACKD_STYLE_SPEC.id)

    const scriptRes = {}
    await handlers.get('/api/shorts-generator/script')(
      { method: 'POST', body: { topic: 'How a Zipper Actually Works', language: 'en' } },
      scriptRes
    )
    assert.equal(scriptRes.statusCode, 200)
    assert.ok(scriptRes.payload.blueprint.shots.length >= 20)

    const renderRes = {}
    await handlers.get('/api/shorts-generator/render')(
      { method: 'POST', body: { blueprint: scriptRes.payload.blueprint, engine: 'hyperframes_25d', executeRender: false } },
      renderRes
    )
    assert.equal(renderRes.statusCode, 200)
    assert.ok(fs.existsSync(renderRes.payload.package.htmlPath))
  })
})
