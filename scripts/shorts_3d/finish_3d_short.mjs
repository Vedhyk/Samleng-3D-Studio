/**
 * Encodes Blender 30fps PNG frames + word-synced Zack D. Films .ass captions + -11.5 LUFS master_mix.mp3
 * into a 1080x1920@30fps YouTube Short MP4.
 */
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'

function fmtAssTime(sec) {
  const s = Math.max(0, Number(sec) || 0)
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const rem = (s % 60).toFixed(2).padStart(5, '0')
  return `${h}:${String(m).padStart(2, '0')}:${rem}`
}

export function writeZackDAssCaptions(wordTimings, outAssPath, options = {}) {
  const byShot = new Map()
  for (const w of wordTimings || []) {
    const arr = byShot.get(w.shotIndex) || []
    arr.push(w)
    byShot.set(w.shotIndex, arr)
  }

  const highlight = Boolean(options.highlight)
  const highlightColor = options.highlightColor || '00FFFF'
  const baseColor = options.baseColor || 'FFFFFF'
  const events = []
  for (const words of byShot.values()) {
    for (let i = 0; i < words.length; i += 3) {
      const chunk = words.slice(i, i + 3)
      if (highlight) {
        chunk.forEach((activeWord, activeIdx) => {
          const start = fmtAssTime(activeWord.startSec)
          const nextStart = activeIdx + 1 < chunk.length ? chunk[activeIdx + 1].startSec : activeWord.endSec + 0.04
          const end = fmtAssTime(Math.max(activeWord.endSec, nextStart))
          const text = chunk
            .map((w, idx) => `{\\c&H${idx === activeIdx ? highlightColor : baseColor}&}${w.word}`)
            .join(' ')
            .replace(/\n/g, ' ')
          events.push(`Dialogue: 0,${start},${end},ZackD,,0,0,0,,${text}`)
        })
      } else {
        const start = fmtAssTime(chunk[0].startSec)
        const end = fmtAssTime(chunk[chunk.length - 1].endSec + 0.04)
        const text = chunk.map((w) => w.word).join(' ').replace(/\n/g, ' ')
        events.push(`Dialogue: 0,${start},${end},ZackD,,0,0,0,,${text}`)
      }
    }
  }

  // PlayResX=1080, PlayResY=1920; Alignment=2 (bottom-center), MarginV=440 (~y=74% from top)
  const ass = [
    '[Script Info]',
    'ScriptType: v4.00+',
    'PlayResX: 1080',
    'PlayResY: 1920',
    'ScaledBorderAndShadow: yes',
    '',
    '[V4+ Styles]',
    'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
    'Style: ZackD,Arial Black,76,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,2,60,60,440,1',
    '',
    '[Events]',
    'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
    ...events
  ].join('\n')

  fs.writeFileSync(outAssPath, ass, 'utf8')
  return outAssPath
}

if (process.argv[1] && process.argv[1].endsWith('finish_3d_short.mjs')) {
  const framesDir = process.argv[2]
  const timingsPath = process.argv[3]
  const audioPath = process.argv[4]
  const outputMp4 = process.argv[5]

  const timings = JSON.parse(fs.readFileSync(timingsPath, 'utf8'))
  const assPath = path.join(path.dirname(framesDir), 'captions.ass')
  writeZackDAssCaptions(timings.wordTimings, assPath)

  const escapedAss = assPath.replace(/\\/g, '/').replace(/:/g, '\\:').replace(/'/g, "\\'")
  fs.mkdirSync(path.dirname(outputMp4), { recursive: true })

  const args = [
    '-y',
    '-framerate', '30',
    '-i', path.join(framesDir, 'frame_%04d.png'),
    '-i', audioPath,
    '-vf', `scale=1080:1920:flags=lanczos,ass='${escapedAss}'`,
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k',
    '-shortest',
    '-movflags', '+faststart',
    outputMp4
  ]

  const res = spawnSync('ffmpeg', args, { stdio: 'inherit' })
  if (res.status !== 0) process.exit(res.status || 1)
  console.log('FINISHED_3D_MP4:', outputMp4)
}
