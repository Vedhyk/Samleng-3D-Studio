import { execFileSync, spawn } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { ZACKD_STYLE_SPEC } from '../../../core/video/shortsBlueprint.js'

const SFX_TAG_MAP = {
  whoosh_soft: 'whoosh-short.mp3',
  whoosh_cutaway: 'whoosh.mp3',
  paper_rustle: 'whoosh-short.mp3',
  paper_unfold: 'pop.mp3',
  snicker: 'pop.mp3',
  click_sharp: 'click.mp3',
  click_snap: 'click.mp3',
  click_rapid: 'click.mp3',
  click_confirm: 'click-soft.mp3',
  clack_pair: 'click.mp3',
  key_jingle: 'key-press.mp3',
  key_clink: 'ping.mp3',
  tug_metal: 'error.mp3',
  rattle_stuck: 'error.mp3',
  thud_soft: 'impact-bass-1.mp3',
  thud_lock: 'impact-bass-1.mp3',
  snap_hard: 'impact-bass-1.mp3',
  music_tense_hit: 'riser.mp3',
  dark_synth_hit: 'impact-bass-2.mp3',
  ui_chime: 'chime.mp3',
  final_sting: 'impact-bass-2.mp3',
  slide_zip: 'whoosh-short.mp3',
  unzip_fast: 'whoosh-short.mp3',
  metal_glide: 'whoosh-short.mp3',
  crunch_jam: 'glitch-1.mp3',
  tug_fail: 'error.mp3',
  metal_bend: 'glitch-2.mp3',
  pop_misalign: 'pop.mp3'
}

export function resolveShortSfxPath(tag, sfxDir, { rootDir = null, cacheDir = null } = {}) {
  const safeTag = String(tag || '').trim()
  const mapped = SFX_TAG_MAP[safeTag] || 'click-soft.mp3'
  const full = path.join(sfxDir, mapped)
  if (fs.existsSync(full)) return full

  if (rootDir && cacheDir) {
    const script = path.join(rootDir, 'scripts', 'shorts_3d', 'procedural_foley.py')
    if (fs.existsSync(script)) {
      const wavPath = path.join(cacheDir, `${safeTag.replace(/[^a-zA-Z0-9_-]/g, '_') || 'click'}.wav`)
      if (!fs.existsSync(wavPath)) {
        try {
          execFileSync('python3', [script, '--kind', safeTag || 'click', '--out', wavPath], {
            stdio: ['ignore', 'pipe', 'pipe'],
            timeout: 15000
          })
        } catch {}
      }
      if (fs.existsSync(wavPath)) return wavPath
    }
  }
  return null
}

/**
 * Builds the FFmpeg filter_complex graph with voiceover-driven sidechain ducking on BGM,
 * frame-synced Foley SFX, and -14/-11.5 LUFS loudnorm + aresample=48000 (avoids 192 kHz upsample).
 */
export function buildAudioFilterComplex({
  hasBgm = false,
  bgmInputIdx = 1,
  sfxEntries = [],
  totalSec = 10,
  revealStartSec = null,
  targetLufs = ZACKD_STYLE_SPEC.audio.targetLufs,
  truePeakDbtp = ZACKD_STYLE_SPEC.audio.truePeakDbtp
}) {
  const filterParts = []
  const mixLabels = []

  if (hasBgm) {
    filterParts.push('[0:a]volume=1.0,asplit=2[vo_mix][vo_sc]')
    mixLabels.push('[vo_mix]')

    const fadeOutStart = Math.max(0, totalSec - 0.9).toFixed(2)
    const volExpr = revealStartSec !== null
      ? `volume='if(gte(t,${Number(revealStartSec).toFixed(2)}),0.10,0.14)':eval=frame`
      : 'volume=0.13'
    filterParts.push(
      `[${bgmInputIdx}:a]atrim=0:${totalSec.toFixed(3)},asetpts=PTS-STARTPTS,lowpass=f=2200,${volExpr},afade=t=out:st=${fadeOutStart}:d=0.85[bgm_pre]`
    )
    filterParts.push('[bgm_pre][vo_sc]sidechaincompress=threshold=0.02:ratio=4:attack=25:release=220[bgm]')
    mixLabels.push('[bgm]')
  } else {
    filterParts.push('[0:a]volume=1.0[vo_mix]')
    mixLabels.push('[vo_mix]')
  }

  for (const entry of sfxEntries) {
    const label = `[sfx${entry.shotIndex}]`
    filterParts.push(`[${entry.inputIdx}:a]volume=0.34,adelay=${entry.delayMs}|${entry.delayMs}${label}`)
    mixLabels.push(label)
  }

  const mixFilter = `${mixLabels.join('')}amix=inputs=${mixLabels.length}:duration=first:dropout_transition=0:normalize=0,loudnorm=I=${targetLufs}:TP=${truePeakDbtp}:LRA=2.5,aresample=48000[out]`
  filterParts.push(mixFilter)
  return filterParts
}

/**
 * Mixes 3 layers into master_mix.mp3 matching Zack D. Films EBU R128 telemetry:
 * 1. Dry male VO (0 dB)
 * 2. Low-passed BGM with voiceover-driven sidechain ducking
 * 3. Frame-synced Foley SFX (-9 dB) anchored to each shot's startSec (procedural fallback if missing)
 * Mastered to target LUFS at 48 kHz.
 */
export async function mixShortAudioMaster({ blueprint, voiceMp3, rootDir, outDir }) {
  const sfxDir = path.join(rootDir, 'promo-video', 'assets-library', 'sfx')
  const sfxCacheDir = path.join(outDir, 'sfx_cache')
  const bgmPath = path.join(sfxDir, 'bgm-upbeat-nocopyright.mp3')
  const outMp3 = path.join(outDir, 'master_mix.mp3')
  const shots = blueprint.shots || []
  const totalSec = shots.length > 0 ? shots[shots.length - 1].endSec : 10

  const inputs = ['-i', voiceMp3]
  let inputIdx = 1

  const hasBgm = fs.existsSync(bgmPath)
  const bgmInputIdx = inputIdx
  if (hasBgm) {
    inputs.push('-stream_loop', '-1', '-i', bgmPath)
    inputIdx += 1
  }

  const revealShot = shots.find((s) => s.lighting === 'dark_reveal' || s.beat === 'reveal')
  const sfxEntries = []
  for (const s of shots) {
    if (!s.sfx || s.sfx === 'none') continue
    const sfxFile = resolveShortSfxPath(s.sfx, sfxDir, { rootDir, cacheDir: sfxCacheDir })
    if (!sfxFile) continue
    const delayMs = Math.max(0, Math.round((s.startSec + 0.08) * 1000))
    inputs.push('-i', sfxFile)
    sfxEntries.push({ inputIdx, shotIndex: s.index, delayMs })
    inputIdx += 1
  }

  const filterParts = buildAudioFilterComplex({
    hasBgm,
    bgmInputIdx,
    sfxEntries,
    totalSec,
    revealStartSec: revealShot ? revealShot.startSec : null
  })

  await new Promise((resolve, reject) => {
    const child = spawn('ffmpeg', [
      '-y',
      ...inputs,
      '-filter_complex', filterParts.join(';'),
      '-map', '[out]',
      '-t', totalSec.toFixed(3),
      '-c:a', 'libmp3lame', '-b:a', '192k',
      outMp3
    ], { cwd: outDir, stdio: ['ignore', 'pipe', 'pipe'] })
    let stderr = ''
    child.stderr.on('data', (d) => { stderr += d.toString() })
    child.on('error', reject)
    child.on('close', (code) => {
      if (code === 0) resolve()
      else reject(new Error(`Audio mix failed (${code}): ${stderr.slice(-400)}`))
    })
  })

  return { masterMp3: outMp3, sfxCount: sfxEntries.length }
}
