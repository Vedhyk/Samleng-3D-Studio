import { spawn } from 'node:child_process'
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

export function resolveShortSfxPath(tag, sfxDir) {
  const mapped = SFX_TAG_MAP[String(tag || '').trim()] || 'click-soft.mp3'
  const full = path.join(sfxDir, mapped)
  return fs.existsSync(full) ? full : null
}

/**
 * Mixes 3 layers into master_mix.mp3 matching Zack D. Films EBU R128 telemetry:
 * 1. Dry male VO (0 dB)
 * 2. Quirky upbeat BGM (-19 dB, subtly filtered/darkened at reveal beat)
 * 3. Frame-synced foley SFX (-9 dB) anchored to each shot's startSec
 * Mastered to -11.5 LUFS, LRA 2.5 LU, -1.0 dBTP.
 */
export async function mixShortAudioMaster({ blueprint, voiceMp3, rootDir, outDir }) {
  const sfxDir = path.join(rootDir, 'promo-video', 'assets-library', 'sfx')
  const bgmPath = path.join(sfxDir, 'bgm-upbeat-nocopyright.mp3')
  const outMp3 = path.join(outDir, 'master_mix.mp3')
  const shots = blueprint.shots || []
  const totalSec = shots.length > 0 ? shots[shots.length - 1].endSec : 10

  const inputs = ['-i', voiceMp3]
  const filterParts = ['[0:a]volume=1.0[vo]']
  const mixLabels = ['[vo]']
  let inputIdx = 1

  if (fs.existsSync(bgmPath)) {
    inputs.push('-stream_loop', '-1', '-i', bgmPath)
    const revealShot = shots.find((s) => s.lighting === 'dark_reveal' || s.beat === 'reveal')
    const fadeOutStart = Math.max(0, totalSec - 0.6).toFixed(2)
    // Lower BGM slightly during dark reveal for dramatic contrast
    const volExpr = revealShot
      ? `volume='if(gte(t,${revealShot.startSec.toFixed(2)}),0.07,0.12)':eval=frame`
      : 'volume=0.11'
    filterParts.push(`[${inputIdx}:a]atrim=0:${totalSec.toFixed(3)},asetpts=PTS-STARTPTS,${volExpr},afade=t=out:st=${fadeOutStart}:d=0.5[bgm]`)
    mixLabels.push('[bgm]')
    inputIdx += 1
  }

  const sfxStartIdx = inputIdx
  for (const s of shots) {
    if (!s.sfx || s.sfx === 'none') continue
    const sfxFile = resolveShortSfxPath(s.sfx, sfxDir)
    if (!sfxFile) continue
    const delayMs = Math.max(0, Math.round((s.startSec + 0.08) * 1000))
    inputs.push('-i', sfxFile)
    const label = `[sfx${s.index}]`
    filterParts.push(`[${inputIdx}:a]volume=0.34,adelay=${delayMs}|${delayMs}${label}`)
    mixLabels.push(label)
    inputIdx += 1
  }

  const mixFilter = `${mixLabels.join('')}amix=inputs=${mixLabels.length}:duration=first:dropout_transition=0:normalize=0,loudnorm=I=${ZACKD_STYLE_SPEC.audio.targetLufs}:TP=${ZACKD_STYLE_SPEC.audio.truePeakDbtp}:LRA=2.5[out]`
  filterParts.push(mixFilter)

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

  return { masterMp3: outMp3, sfxCount: inputIdx - sfxStartIdx }
}
