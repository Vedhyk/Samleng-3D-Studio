import { spawn } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { ZACKD_STYLE_SPEC } from '../../../core/video/shortsBlueprint.js'
import { probeShortsCapabilities } from './referenceAnalyzer.js'

function runProcess(bin, args, { cwd, timeoutMs = 300000 } = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(bin, args, { cwd, stdio: ['ignore', 'pipe', 'pipe'] })
    let stdout = ''
    let stderr = ''
    const timer = setTimeout(() => {
      try { child.kill('SIGTERM') } catch {}
      reject(new Error(`Render timed out: ${bin}`))
    }, timeoutMs)
    child.stdout.on('data', (d) => { stdout += d.toString() })
    child.stderr.on('data', (d) => { stderr += d.toString() })
    child.on('error', (err) => { clearTimeout(timer); reject(err) })
    child.on('close', (code) => {
      clearTimeout(timer)
      if (code === 0) resolve({ stdout, stderr })
      else reject(new Error(`${bin} exited ${code}: ${stderr.slice(-400)}`))
    })
  })
}

/**
 * Post-export MP4 decode/seek & dimension QA gate (adapted from openmotion/hyperframes.ts).
 */
export async function verifyRenderedShort(mp4Path) {
  if (!mp4Path || !fs.existsSync(mp4Path)) {
    return { ok: false, error: 'Output MP4 does not exist.' }
  }
  const probe = await runProcess('ffprobe', [
    '-v', 'error',
    '-show_entries', 'format=duration,size:stream=codec_type,width,height,r_frame_rate',
    '-of', 'json',
    mp4Path
  ], { timeoutMs: 30000 })

  const parsed = JSON.parse(probe.stdout || '{}')
  const videoStream = (parsed.streams || []).find((s) => s.codec_type === 'video')
  const durationSec = Number(parsed?.format?.duration) || 0
  const sizeBytes = Number(parsed?.format?.size) || 0

  const issues = []
  if (!videoStream) issues.push('Missing video stream.')
  if (videoStream && (videoStream.width !== ZACKD_STYLE_SPEC.width || videoStream.height !== ZACKD_STYLE_SPEC.height)) {
    issues.push(`Expected ${ZACKD_STYLE_SPEC.width}x${ZACKD_STYLE_SPEC.height}, got ${videoStream.width}x${videoStream.height}.`)
  }
  if (durationSec <= 0) issues.push('Duration is 0s.')
  if (sizeBytes < 1024) issues.push('Output file is unexpectedly tiny.')

  return {
    ok: issues.length === 0,
    mp4Path,
    durationSec: Number(durationSec.toFixed(2)),
    sizeBytes,
    width: videoStream?.width || 0,
    height: videoStream?.height || 0,
    issues
  }
}

/**
 * Executes a HyperFrames 2.5D render to MP4 and verifies the output.
 */
export async function renderHyperFramesToMp4({ compDir, outputMp4, quality = 'standard' }) {
  const caps = probeShortsCapabilities()
  if (!caps.paths.hyperframes) {
    throw new Error('hyperframes CLI is not installed on PATH.')
  }
  fs.mkdirSync(path.dirname(outputMp4), { recursive: true })
  await runProcess(caps.paths.hyperframes, [
    'render', compDir,
    '--output', outputMp4,
    '--quality', quality
  ], { cwd: compDir, timeoutMs: 300000 })
  return verifyRenderedShort(outputMp4)
}

/**
 * Normalizes audio track to Zack D. Films loudness target (-11.5 LUFS, -1.0 dBTP).
 */
export async function normalizeShortAudio({ inputAudio, outputAudio }) {
  const caps = probeShortsCapabilities()
  if (!caps.paths.ffmpeg) throw new Error('ffmpeg is required for audio normalization.')
  await runProcess(caps.paths.ffmpeg, [
    '-y', '-i', inputAudio,
    '-af', `loudnorm=I=${ZACKD_STYLE_SPEC.audio.targetLufs}:TP=${ZACKD_STYLE_SPEC.audio.truePeakDbtp}:LRA=${ZACKD_STYLE_SPEC.audio.maxLra}`,
    outputAudio
  ], { timeoutMs: 60000 })
  return { ok: true, outputAudio }
}
