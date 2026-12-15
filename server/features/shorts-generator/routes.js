import fs from 'node:fs'
import path from 'node:path'
import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { registerCompleteBuilds } from './completeBuilds.js'
import {
  BEAT_STRUCTURE,
  TITLE_FORMULAS,
  ZACKD_STYLE_SPEC,
  validateShortsBlueprint
} from '../../../core/video/shortsBlueprint.js'
import { analyzeReferenceShort, probeShortsCapabilities } from './referenceAnalyzer.js'
import { generateShortsBlueprint } from './scriptDirector.js'
import { buildScultaProp, generateScultaPropDsl } from './propBuilder.js'
import { buildBlenderEeveeScript, buildHyperFramesComposition } from './sceneRenderer.js'
import { renderHyperFramesToMp4 } from './finishAndQa.js'
import { generateShotKeyframes, generateStyleLockSheet, synthesizeBlueprintVoice } from './mediaGenerator.js'
import { mixShortAudioMaster } from './audioMixer.js'
import { getTextConfig } from '../../providerConfig.js'

/**
 * REST API routes for the Zack D. Films 3D Animated Shorts Generator.
 */
export function registerShortsGeneratorRoutes(server, { rootDir, readJson, sendJson, generateAiResponse, jobs }) {
  registerCompleteBuilds(server, { rootDir, readJson, sendJson })
  const workRoot = path.join(rootDir, 'tmp', 'shorts-generator')

  server.middlewares.use('/api/shorts-generator/spec', (req, res) => {
    if (req.method !== 'GET') return sendJson(res, 405, { success: false, error: 'Method not allowed' })
    sendJson(res, 200, {
      success: true,
      styleSpec: ZACKD_STYLE_SPEC,
      titleFormulas: TITLE_FORMULAS,
      beats: BEAT_STRUCTURE
    })
  })

  server.middlewares.use('/api/shorts-generator/capabilities', (req, res) => {
    if (req.method !== 'GET') return sendJson(res, 405, { success: false, error: 'Method not allowed' })
    sendJson(res, 200, { success: true, capabilities: probeShortsCapabilities() })
  })

  server.middlewares.use('/api/shorts-generator/analyze', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed' })
    try {
      const body = await readJson(req)
      const url = String(body.url || '').trim()
      if (!url) return sendJson(res, 400, { success: false, error: 'Reference URL is required.' })
      const workDir = path.join(workRoot, `ref-${Date.now().toString(36)}`)
      const analysis = await analyzeReferenceShort({ url, workDir })
      sendJson(res, 200, { success: true, analysis })
    } catch (err) {
      sendJson(res, 500, { success: false, error: err.message || 'Reference analysis failed.' })
    }
  })

  server.middlewares.use('/api/shorts-generator/script', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed' })
    try {
      const body = await readJson(req)
      const topic = String(body.topic || '').trim()
      if (!topic) return sendJson(res, 400, { success: false, error: 'Topic is required.' })
      const language = body.language === 'km' ? 'km' : 'en'
      const brandTag = String(body.brandTag || 'SAMLENG 3D').slice(0, 24)
      const result = await generateShortsBlueprint({
        topic,
        language,
        brandTag,
        referenceSummary: body.referenceSummary || null,
        generateAiResponse: body.useLlm === false ? null : generateAiResponse
      })
      sendJson(res, 200, { success: true, ...result })
    } catch (err) {
      sendJson(res, 500, { success: false, error: err.message || 'Script generation failed.' })
    }
  })

  server.middlewares.use('/api/shorts-generator/props', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed' })
    try {
      const body = await readJson(req)
      const propName = String(body.propName || 'lock_box').trim()
      const dsl = body.dsl || generateScultaPropDsl({ propName, cutaway: body.cutaway !== false }).dsl
      const outDir = path.join(workRoot, 'props')
      const compiled = await buildScultaProp({ propName, dsl, outDir })
      sendJson(res, 200, { success: true, prop: compiled })
    } catch (err) {
      sendJson(res, 500, { success: false, error: err.message || 'Prop compilation failed.' })
    }
  })

  server.middlewares.use('/api/shorts-generator/render', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed' })
    try {
      const body = await readJson(req)
      const blueprint = body.blueprint
      if (!blueprint || !Array.isArray(blueprint.shots) || blueprint.shots.length === 0) {
        return sendJson(res, 400, { success: false, error: 'A valid blueprint with shots is required.' })
      }
      const engine = body.engine === 'blender_eevee' ? 'blender_eevee' : 'hyperframes_25d'
      const executeRender = body.executeRender === true
      const generateMedia = body.generateMedia === true
      const outDir = path.join(workRoot, `build-${blueprint.id || Date.now().toString(36)}`)
      const validation = validateShortsBlueprint(blueprint)

      const runBuild = async () => {
        if (engine === 'blender_eevee') {
          const pkg = buildBlenderEeveeScript(blueprint, outDir, { propsDir: path.join(workRoot, 'props') })
          return { package: pkg, validation, rendered: null }
        }
        let activeBlueprint = blueprint
        let wordTimings = null
        let audioFile = null
        if (generateMedia) {
          const apiKey = process.env.GEMINI_API_KEY || getTextConfig()?.apiKey
          if (apiKey) {
            const sheet = await generateStyleLockSheet({ blueprint: activeBlueprint, outDir, apiKey })
            const imgFiles = await generateShotKeyframes({ blueprint: activeBlueprint, outDir, styleSheetPath: sheet, apiKey })
            activeBlueprint = { ...activeBlueprint, shots: activeBlueprint.shots.map((s, i) => ({ ...s, imageFile: imgFiles[i] })) }
          }
          const pythonPath = path.join(rootDir, '.venv', 'bin', 'python')
          const voice = await synthesizeBlueprintVoice({ blueprint: activeBlueprint, outDir, pythonPath })
          wordTimings = voice.wordTimings
          activeBlueprint = {
            ...activeBlueprint,
            shots: activeBlueprint.shots.map((s, i) => ({ ...s, ...(voice.shotTimings[i] || {}) }))
          }
          await mixShortAudioMaster({ blueprint: activeBlueprint, voiceMp3: voice.voiceMp3, rootDir, outDir })
          audioFile = 'master_mix.mp3'
        }
        const pkg = buildHyperFramesComposition(activeBlueprint, outDir, { wordTimings, audioFile })
        let rendered = null
        if (executeRender) {
          const outputMp4 = path.join(outDir, `${activeBlueprint.id || 'short'}.mp4`)
          rendered = await renderHyperFramesToMp4({ compDir: outDir, outputMp4, quality: body.quality || 'standard' })
        }
        return { package: pkg, validation: validateShortsBlueprint(activeBlueprint), rendered }
      }

      if (executeRender && jobs?.create) {
        const job = jobs.create('shorts-generator-render', async () => runBuild(), { request: { engine, id: blueprint.id } })
        return sendJson(res, 202, { success: true, jobId: job.id, status: job.status })
      }

      const result = await runBuild()
      sendJson(res, 200, { success: true, ...result })
    } catch (err) {
      sendJson(res, 500, { success: false, error: err.message || 'Render build failed.' })
    }
  })

  const execFileAsync = promisify(execFile)
  server.middlewares.use('/api/shorts-generator/critic', async (req, res) => {
    if (req.method !== 'POST') return sendJson(res, 405, { success: false, error: 'Method not allowed' })
    try {
      const body = await readJson(req)
      const slug = String(body.slug || '').trim().replace(/[^a-zA-Z0-9_-]/g, '')
      if (!slug) return sendJson(res, 400, { success: false, error: 'Valid slug is required.' })
      const previewDir = path.resolve(rootDir, 'tmp', `${slug}_preview`)
      const tmpRoot = path.resolve(rootDir, 'tmp')
      if (!previewDir.startsWith(tmpRoot + path.sep)) {
        return sendJson(res, 400, { success: false, error: 'Invalid preview directory.' })
      }
      if (!fs.existsSync(previewDir)) {
        return sendJson(res, 404, { success: false, error: 'Preview directory not found.' })
      }
      const venvPython = path.join(rootDir, '.venv', 'bin', 'python')
      const pythonBin = fs.existsSync(venvPython) ? venvPython : 'python3'
      const script = [
        'import json, sys',
        'sys.path.insert(0, sys.argv[3])',
        'from review.visual_critic import critique_episode',
        'report = critique_episode(sys.argv[1], require_review=sys.argv[2] == "1")',
        'print(json.dumps(report))',
      ].join('; ')
      const shorts3dDir = path.resolve(process.cwd(), 'scripts', 'shorts_3d')
      const { stdout } = await execFileAsync(
        pythonBin,
        ['-c', script, previewDir, body.requireReview === true ? '1' : '0', shorts3dDir],
        { cwd: rootDir, timeout: 15000 }
      )
      const report = JSON.parse(stdout.trim())
      sendJson(res, 200, { success: true, report })
    } catch (err) {
      sendJson(res, 500, { success: false, error: err.message || 'Critic audit failed.' })
    }
  })
}
