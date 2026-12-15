/**
 * Canonical 3D Animated Shorts Blueprint & Zack D. Films Style Spec.
 * Pure, deterministic core module (no fs/network side effects).
 * Synthesizes:
 * - Frame-by-frame reverse engineering of @zackdfilms (BoHBOOExqds, 6.7M views)
 * - rea-video tiered VIDEO.md IR
 * - openmotion MOTION.md / motion-package.json contract
 * - autoclip quality.py deterministic cue-snapping guardrails
 */
import crypto from 'node:crypto'

export const ZACKD_STYLE_SPEC = Object.freeze({
  id: 'zackd-3d-explainer-v1',
  label: 'Zack D. Films 3D Explainer (90% Fidelity Spec)',
  width: 1080,
  height: 1920,
  fps: 30,
  durationSec: { min: 35, target: 54, max: 75 },
  shotCount: { min: 20, target: 26, max: 32 },
  firstCutSec: { min: 1.4, target: 2.0, max: 2.6 },
  shotDurationSec: { min: 0.7, avgTarget: 2.0, medianTarget: 1.45, max: 5.0 },
  twistShotDurationSec: { min: 0.6, max: 1.8 },
  wps: { min: 2.6, target: 3.0, max: 3.4 },
  studioVoid: {
    neutralInner: '#3fd4dc',
    neutralOuter: '#1fb5be',
    revealInner: '#243447',
    revealOuter: '#131b24'
  },
  captions: {
    yPercent: 76,
    fontFamily: 'Inter, system-ui, sans-serif',
    color: '#FFFFFF',
    strokeColor: '#000000',
    strokePx: 3,
    wordsPerCard: { min: 2, max: 4 },
    sentenceCase: true,
    noBox: true,
    noEmoji: true
  },
  audio: {
    targetLufs: -11.5,
    maxLra: 3.0,
    truePeakDbtp: -1.0,
    voDb: 0,
    bgmDb: -20,
    sfxDb: -10,
    maxSilenceSec: 0.15
  }
})

export const TITLE_FORMULAS = Object.freeze([
  { id: 'how_works', label: 'How It Works', template: 'How [Mechanism] Actually Works' },
  { id: 'old_problem', label: 'Old Problem', template: 'Why Old [Everyday Thing] Used to [Fail]' },
  { id: 'small_to_big', label: 'Small to Big', template: 'How a [Plain Thing] Becomes a [Huge Thing]' },
  { id: 'beginner_mistake', label: 'Never Do X', template: 'Never [Classic Mistake] When [Situation]' }
])

export const BEAT_STRUCTURE = Object.freeze([
  { id: 'hook', label: 'Hook & Relatable Setup', shareStart: 0.0, shareEnd: 0.1, mood: 'curious' },
  { id: 'failure', label: 'Obvious Attempt Fails', shareStart: 0.1, shareEnd: 0.35, mood: 'playful' },
  { id: 'mechanism', label: 'Clever Physical Mechanism', shareStart: 0.35, shareEnd: 0.65, mood: 'clever' },
  { id: 'twist', label: 'Twist / Hidden Flaw (+35% Cuts)', shareStart: 0.62, shareEnd: 0.8, mood: 'tense' },
  { id: 'reveal', label: 'Real-World Reveal & Punchline', shareStart: 0.8, shareEnd: 0.91, mood: 'dark_reveal' },
  { id: 'outro', label: 'Payoff Hold & Curiosity CTA', shareStart: 0.91, shareEnd: 1.0, mood: 'dark_reveal' }
])

export function countSpokenWords(text) {
  const cleaned = String(text || '').trim()
  if (!cleaned) return 0
  // Handle both Latin space-delimited words and Khmer (approx 1 word per 4.5 chars when unspaced)
  const khmerChars = (cleaned.match(/[\u1780-\u17FF]/g) || []).length
  const latinWords = cleaned.replace(/[\u1780-\u17FF]+/g, ' ').trim().split(/\s+/).filter(Boolean).length
  const khmerWords = khmerChars > 0 ? Math.max(1, Math.round(khmerChars / 4.5)) : 0
  return latinWords + khmerWords
}

/**
 * Deterministic cue-snapping & gapless timeline builder (adapted from autoclip/quality.py).
 * Snaps shot durations to actual word counts / word boundaries and prevents overlap or dead air.
 */
export function snapShotTimings(shots, { targetWps = ZACKD_STYLE_SPEC.wps.target, wordTimings = null } = {}) {
  if (!Array.isArray(shots) || shots.length === 0) return []
  let cursor = 0
  const hasWords = Array.isArray(wordTimings) && wordTimings.length > 0
  let wordIdx = 0

  return shots.map((shot, idx) => {
    const words = Math.max(1, countSpokenWords(shot.narration))
    const isTwist = shot.beat === 'twist'
    const minDur = isTwist ? ZACKD_STYLE_SPEC.twistShotDurationSec.min : ZACKD_STYLE_SPEC.shotDurationSec.min
    const maxDur = idx === 0
      ? ZACKD_STYLE_SPEC.firstCutSec.max
      : (shot.beat === 'outro' ? 3.5 : (isTwist ? 2.8 : ZACKD_STYLE_SPEC.shotDurationSec.max))

    let startSec = cursor
    let endSec
    if (hasWords && wordIdx < wordTimings.length) {
      const sliceEnd = Math.min(wordTimings.length - 1, wordIdx + words - 1)
      startSec = idx === 0 ? 0 : Math.max(cursor, Number(wordTimings[wordIdx].startSec) || cursor)
      endSec = Math.max(startSec + minDur, Number(wordTimings[sliceEnd].endSec) || startSec + words / targetWps)
      wordIdx = sliceEnd + 1
    } else {
      const rawDur = Number(shot.durationSec) || (words / targetWps)
      const clampedDur = Math.min(maxDur, Math.max(minDur, rawDur))
      endSec = startSec + clampedDur
    }

    startSec = Number(startSec.toFixed(3))
    endSec = Number(endSec.toFixed(3))
    cursor = endSec

    return {
      ...shot,
      index: idx + 1,
      startSec,
      endSec,
      durationSec: Number((endSec - startSec).toFixed(3)),
      wordCount: words
    }
  })
}

/**
 * Splits a shot's narration into Zack D. Films 2-4 word caption cards synced to shot timing.
 */
export function buildCaptionCards(shots) {
  const cards = []
  for (const shot of shots || []) {
    const tokens = String(shot.narration || '').trim().split(/\s+/).filter(Boolean)
    if (tokens.length === 0) continue
    const chunks = []
    for (let i = 0; i < tokens.length; i += 3) {
      chunks.push(tokens.slice(i, i + 3).join(' '))
    }
    const dur = Math.max(0.4, (shot.endSec - shot.startSec) || shot.durationSec || 1.5)
    const slice = dur / chunks.length
    chunks.forEach((text, cIdx) => {
      cards.push({
        shotIndex: shot.index,
        startSec: Number((shot.startSec + cIdx * slice).toFixed(3)),
        endSec: Number((shot.startSec + (cIdx + 1) * slice).toFixed(3)),
        text
      })
    })
  }
  return cards
}

/**
 * Scores a Shorts blueprint against the empirical Zack D. Films 90% fidelity spec.
 */
export function validateShortsBlueprint(blueprint) {
  const issues = []
  const shots = Array.isArray(blueprint?.shots) ? blueprint.shots : []
  const totalSec = shots.length > 0 ? shots[shots.length - 1].endSec : 0
  const totalWords = shots.reduce((acc, s) => acc + countSpokenWords(s.narration), 0)
  const wps = totalSec > 0 ? Number((totalWords / totalSec).toFixed(2)) : 0
  const firstCut = shots.length > 0 ? shots[0].durationSec : 0
  const avgShot = shots.length > 0 ? Number((totalSec / shots.length).toFixed(2)) : 0

  if (!blueprint?.title || blueprint.title.length > 60) {
    issues.push({ code: 'TITLE_LENGTH', severity: 'warn', message: 'Title should be 1-60 chars in Title Case.' })
  }
  if (shots.length < ZACKD_STYLE_SPEC.shotCount.min) {
    issues.push({ code: 'LOW_SHOT_COUNT', severity: 'error', message: `Only ${shots.length} shots; target ${ZACKD_STYLE_SPEC.shotCount.min}-${ZACKD_STYLE_SPEC.shotCount.max}.` })
  }
  if (firstCut > ZACKD_STYLE_SPEC.firstCutSec.max) {
    issues.push({ code: 'SLOW_FIRST_CUT', severity: 'warn', message: `First cut at ${firstCut}s exceeds ${ZACKD_STYLE_SPEC.firstCutSec.max}s hook budget.` })
  }
  if (wps < ZACKD_STYLE_SPEC.wps.min || wps > ZACKD_STYLE_SPEC.wps.max) {
    issues.push({ code: 'WPS_OUT_OF_BAND', severity: 'warn', message: `Narration pace ${wps} WPS outside ${ZACKD_STYLE_SPEC.wps.min}-${ZACKD_STYLE_SPEC.wps.max} WPS.` })
  }

  let consecutiveMedium = 0
  let maxConsecutiveMedium = 0
  for (const s of shots) {
    if (String(s.shotType || '').toLowerCase().includes('med')) {
      consecutiveMedium += 1
      maxConsecutiveMedium = Math.max(maxConsecutiveMedium, consecutiveMedium)
    } else {
      consecutiveMedium = 0
    }
  }
  if (maxConsecutiveMedium > 2) {
    issues.push({ code: 'CAMERA_MONOTONY', severity: 'warn', message: `${maxConsecutiveMedium} consecutive medium shots; intercut macro prop inserts every 1-2 shots.` })
  }

  const hasDarkReveal = shots.some((s) => s.lighting === 'dark_reveal' || s.beat === 'reveal')
  if (!hasDarkReveal) {
    issues.push({ code: 'MISSING_REVEAL_SHIFT', severity: 'warn', message: 'Missing dark lighting shift on final real-world reveal beat.' })
  }

  const penalty = issues.reduce((sum, i) => sum + (i.severity === 'error' ? 20 : 8), 0)
  const fidelityScore = Math.max(0, Math.min(100, 100 - penalty))

  return {
    ok: !issues.some((i) => i.severity === 'error'),
    fidelityScore,
    metrics: { totalSec: Number(totalSec.toFixed(2)), shotCount: shots.length, firstCutSec: firstCut, avgShotSec: avgShot, totalWords, wps },
    issues
  }
}

/**
 * Emits rea-video compatible tiered VIDEO.md IR for human/agent inspection.
 */
export function serializeVideoMd(blueprint) {
  const report = validateShortsBlueprint(blueprint)
  const lines = [
    `# VIDEO.md — ${blueprint.title || 'Untitled Short'}`,
    '',
    '## L0 Card',
    `- **Style:** ${blueprint.styleId || ZACKD_STYLE_SPEC.id}`,
    `- **Language:** ${blueprint.language || 'en'}`,
    `- **Duration:** ${report.metrics.totalSec}s | **Shots:** ${report.metrics.shotCount} | **Pace:** ${report.metrics.wps} WPS`,
    `- **Fidelity Score:** ${report.fidelityScore}/100`,
    '',
    '## L1 Color-Coded Cast & Props',
    ...(blueprint.actors || []).map((a) => `- **${a.name}** (${a.color}): prop \`${a.heroProp}\``),
    '',
    '## L2 Shot Timeline',
    '| # | Time | Dur | Beat | Shot | Lighting | Narration | Foley SFX |',
    '|---|---|---|---|---|---|---|---|',
    ...(blueprint.shots || []).map((s) =>
      `| ${s.index} | ${s.startSec.toFixed(1)}-${s.endSec.toFixed(1)}s | ${s.durationSec.toFixed(1)}s | ${s.beat} | ${s.shotType} | ${s.lighting || 'studio_teal'} | ${String(s.narration || '').replace(/\|/g, '/')} | ${s.sfx || 'none'} |`
    )
  ]
  return lines.join('\n')
}

/**
 * Emits OpenMotion-inspired MOTION.md + hashed motion-package.json contract.
 */
export function serializeMotionPackage(blueprint) {
  const videoMd = serializeVideoMd(blueprint)
  const hash = crypto.createHash('sha256').update(JSON.stringify(blueprint)).digest('hex').slice(0, 16)
  const motionMd = [
    `# MOTION.md — ${blueprint.title || 'Untitled Short'}`,
    '',
    '## Invariants',
    `- Aspect: ${ZACKD_STYLE_SPEC.width}x${ZACKD_STYLE_SPEC.height} @ ${ZACKD_STYLE_SPEC.fps}fps`,
    `- Zero intro card; frame 1 opens mid-action.`,
    `- Captions: sentence case, white + 3px black stroke at y=${ZACKD_STYLE_SPEC.captions.yPercent}%.`,
    `- Audio: ${ZACKD_STYLE_SPEC.audio.targetLufs} LUFS, LRA <= ${ZACKD_STYLE_SPEC.audio.maxLra} LU, 0 silences > ${ZACKD_STYLE_SPEC.audio.maxSilenceSec}s.`,
    '',
    '## Render Engines Supported',
    '- `hyperframes_25d` (fast draft, GSAP camera rig + 9:16 keyframes)',
    '- `blender_eevee` (3D master, EEVEE cyclorama + Sculta .glb props)'
  ].join('\n')

  const manifest = {
    schemaVersion: '0.2',
    packageId: blueprint.id || `short-${hash}`,
    contentHash: hash,
    styleId: blueprint.styleId || ZACKD_STYLE_SPEC.id,
    files: ['VIDEO.md', 'MOTION.md', 'blueprint.json']
  }

  return { videoMd, motionMd, manifest }
}
