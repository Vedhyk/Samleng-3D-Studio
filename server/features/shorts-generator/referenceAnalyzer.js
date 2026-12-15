import { execFileSync, spawn } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { ZACKD_STYLE_SPEC } from '../../../core/video/shortsBlueprint.js'

function hasBinary(cmd, extraPaths = []) {
  for (const candidate of [cmd, ...extraPaths]) {
    try {
      if (candidate.startsWith('/')) {
        if (fs.existsSync(candidate)) return candidate
        continue
      }
      const resolved = execFileSync('which', [candidate], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim()
      if (resolved) return resolved
    } catch {}
  }
  return null
}

/**
 * Probes local CLI tools used by the 3D Shorts pipeline.
 * GPL-3.0 tools (sculta) and external renderers (blender, rea-video) are strictly subprocess-invoked.
 */
export function probeShortsCapabilities() {
  const ffmpeg = hasBinary('ffmpeg', ['/opt/homebrew/bin/ffmpeg'])
  const ytDlp = hasBinary('yt-dlp', ['/opt/homebrew/bin/yt-dlp'])
  const hyperframes = hasBinary('hyperframes', [path.join(process.env.HOME || '', '.npm-global/bin/hyperframes')])
  const blender = hasBinary('blender', ['/Applications/Blender.app/Contents/MacOS/blender'])
  const sculta = hasBinary('sculta', [path.join(process.env.HOME || '', '.cargo/bin/sculta')])
  const rustBlenderMcp = hasBinary('rust-blender-mcp', [path.join(process.env.HOME || '', '.cargo/bin/rust-blender-mcp')])
  const reaVideo = hasBinary('rea-video')

  return {
    ffmpeg: Boolean(ffmpeg),
    ytDlp: Boolean(ytDlp),
    hyperframes: Boolean(hyperframes),
    blender: Boolean(blender),
    sculta: Boolean(sculta),
    rustBlenderMcp: Boolean(rustBlenderMcp),
    reaVideo: Boolean(reaVideo),
    paths: { ffmpeg, ytDlp, hyperframes, blender, sculta, rustBlenderMcp, reaVideo },
    recommendedEngine: blender ? 'blender_eevee' : 'hyperframes_25d'
  }
}

function runCmd(bin, args, { cwd, timeoutMs = 120000 } = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(bin, args, { cwd, stdio: ['ignore', 'pipe', 'pipe'] })
    let stdout = ''
    let stderr = ''
    const timer = setTimeout(() => {
      try { child.kill('SIGTERM') } catch {}
      reject(new Error(`Command timed out: ${bin} ${args.join(' ')}`))
    }, timeoutMs)

    child.stdout.on('data', (d) => { stdout += d.toString() })
    child.stderr.on('data', (d) => { stderr += d.toString() })
    child.on('error', (err) => { clearTimeout(timer); reject(err) })
    child.on('close', (code) => {
      clearTimeout(timer)
      if (code === 0) resolve({ stdout, stderr })
      else reject(new Error(`${bin} exited with code ${code}: ${stderr.slice(-400)}`))
    })
  })
}

export function parseFfmpegSceneCuts(stderrText, minGapSec = 0.4) {
  const regex = /pts_time:([0-9.]+)/g
  const raw = []
  let m
  while ((m = regex.exec(stderrText)) !== null) {
    raw.push(Number(m[1]))
  }
  const cuts = []
  for (const t of raw) {
    if (t < 0.25) continue
    if (cuts.length === 0 || t - cuts[cuts.length - 1] >= minGapSec) {
      cuts.push(Number(t.toFixed(3)))
    }
  }
  return cuts
}

export function parseEbur128Summary(stderrText) {
  const iMatch = stderrText.match(/I:\s*(-?[0-9.]+)\s*LUFS/)
  const lraMatch = stderrText.match(/LRA:\s*([0-9.]+)\s*LU/)
  return {
    integratedLufs: iMatch ? Number(iMatch[1]) : null,
    lraLu: lraMatch ? Number(lraMatch[1]) : null
  }
}

/**
 * Reverse-engineers a reference Short URL (YouTube Shorts) into pacing + loudness telemetry.
 * Uses rea-video CLI when available, falling back to yt-dlp + ffmpeg scene >= 0.08 detection.
 */
export async function analyzeReferenceShort({ url, workDir }) {
  if (!url || !/^https?:\/\//i.test(url)) {
    throw new Error('A valid http(s) reference video URL is required.')
  }
  const caps = probeShortsCapabilities()
  if (!caps.paths.ytDlp || !caps.paths.ffmpeg) {
    throw new Error('yt-dlp and ffmpeg are required to analyze a reference Short.')
  }

  fs.mkdirSync(workDir, { recursive: true })
  const videoPath = path.join(workDir, 'reference.mp4')

  await runCmd(caps.paths.ytDlp, [
    '-f', 'best[height<=1080][ext=mp4]/best[ext=mp4]/best',
    '--no-playlist',
    '-o', videoPath,
    url
  ], { cwd: workDir, timeoutMs: 90000 })

  let reaVideoMd = null
  if (caps.paths.reaVideo) {
    try {
      const reaOut = path.join(workDir, 'rea')
      await runCmd(caps.paths.reaVideo, ['decompose', videoPath, '-o', reaOut], { cwd: workDir, timeoutMs: 120000 })
      const mdPath = path.join(reaOut, 'VIDEO.md')
      if (fs.existsSync(mdPath)) reaVideoMd = fs.readFileSync(mdPath, 'utf8')
    } catch {}
  }

  // Empirical Zack D. Films threshold: uniform cyclorama backdrop requires scene >= 0.08
  const sceneRes = await runCmd(caps.paths.ffmpeg, [
    '-i', videoPath,
    '-vf', "select='gt(scene,0.08)',showinfo",
    '-f', 'null', '-'
  ], { cwd: workDir })

  const audioRes = await runCmd(caps.paths.ffmpeg, [
    '-i', videoPath,
    '-af', 'ebur128=peak=true',
    '-f', 'null', '-'
  ], { cwd: workDir })

  const probeRes = await runCmd('ffprobe', [
    '-v', 'error',
    '-show_entries', 'format=duration:stream=width,height',
    '-of', 'json',
    videoPath
  ], { cwd: workDir })

  const probe = JSON.parse(probeRes.stdout || '{}')
  const durationSec = Number(probe?.format?.duration) || 0
  const cuts = parseFfmpegSceneCuts(sceneRes.stderr, 0.4)
  const shotCount = cuts.length + 1
  const avgShotSec = shotCount > 0 ? Number((durationSec / shotCount).toFixed(2)) : 0
  const loudness = parseEbur128Summary(audioRes.stderr)

  return {
    sourceUrl: url,
    analyzer: reaVideoMd ? 'rea-video+ffmpeg' : 'ffmpeg-forensics',
    durationSec: Number(durationSec.toFixed(2)),
    shotCount,
    firstCutSec: cuts[0] || 0,
    avgShotSec,
    cuts,
    loudness,
    reaVideoMd,
    styleSpec: ZACKD_STYLE_SPEC
  }
}
