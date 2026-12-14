/**
 * Normalizes model-produced performance fields back to the project cue contract.
 *
 * The provider schema can only express enums/numbers (pitch: low|mid|high,
 * rate: 0.5..2, intensity: 1..5), while stored projects and the TTS stage expect
 * pitch "+3Hz"-style strings, rate "+6%", and intensity "low|medium|high".
 * scripts/pipeline/emotional_tts.py parses pitch by stripping "Hz"/"+" and rate only
 * when it ends with "%", so an enum or ratio reaching the cue would silently be ignored.
 */

const clamp = (value, min, max) => Math.min(max, Math.max(min, value))

/** 0 renders unsigned, everything else keeps its explicit sign so the TTS parser stays unambiguous. */
const formatSigned = (value, unit) => (value === 0 ? `0${unit}` : `${value > 0 ? '+' : ''}${value}${unit}`)

/** Maps low/mid/high or a raw number to the "+NHz" cue format. Returns null when unusable. */
export function normalizeCuePitch(value) {
  if (typeof value === 'number' && Number.isFinite(value)) return formatSigned(Math.round(value), 'Hz')
  if (typeof value !== 'string' || !value.trim()) return null
  const text = value.trim().toLowerCase()
  if (text.endsWith('hz')) {
    const parsed = Number(text.replace(/hz$/, '').replace(/^\+/, ''))
    return Number.isFinite(parsed) ? formatSigned(Math.round(parsed), 'Hz') : null
  }
  if (text === 'low' || text === 'deep' || text === 'lower') return '-2Hz'
  if (text === 'mid' || text === 'medium' || text === 'neutral' || text === 'normal') return '0Hz'
  if (text === 'high' || text === 'higher' || text === 'shrill') return '+2Hz'
  const numeric = Number(text)
  return Number.isFinite(numeric) ? formatSigned(Math.round(numeric), 'Hz') : null
}

/** Maps a 0.5..2 ratio or a raw percentage to the "+N%" cue format. Returns null when unusable. */
export function normalizeCueRate(value) {
  if (typeof value === 'number' && Number.isFinite(value)) {
    return formatSigned(clamp(Math.round((value - 1) * 100), -20, 20), '%')
  }
  if (typeof value !== 'string' || !value.trim()) return null
  const text = value.trim()
  if (text.endsWith('%')) {
    const parsed = Number(text.replace(/%$/, '').replace(/^\+/, ''))
    return Number.isFinite(parsed) ? formatSigned(Math.round(clamp(parsed, -20, 20)), '%') : null
  }
  const numeric = Number(text)
  return Number.isFinite(numeric) ? normalizeCueRate(numeric) : null
}

/** Maps 1..5 or a word to the project's low/medium/high intensity vocabulary. */
export function normalizeCueIntensity(value) {
  if (typeof value === 'number' && Number.isFinite(value)) {
    if (value <= 2) return 'low'
    if (value < 4) return 'medium'
    return 'high'
  }
  if (typeof value !== 'string' || !value.trim()) return null
  const text = value.trim().toLowerCase()
  if (['low', 'soft', 'gentle', 'quiet'].includes(text)) return 'low'
  if (['medium', 'mid', 'moderate', 'normal'].includes(text)) return 'medium'
  if (['high', 'strong', 'intense', 'loud'].includes(text)) return 'high'
  const numeric = Number(text)
  return Number.isFinite(numeric) ? normalizeCueIntensity(numeric) : null
}

/**
 * Normalizes the three performance fields while preserving any legacy value already
 * in the project contract. Unknown shapes fall back to the previous cue value.
 */
export function normalizeCuePerformance({ pitch, rate, intensity } = {}, fallback = {}) {
  return {
    pitch: normalizeCuePitch(pitch) ?? fallback.pitch ?? null,
    rate: normalizeCueRate(rate) ?? fallback.rate ?? null,
    intensity: normalizeCueIntensity(intensity) ?? fallback.intensity ?? null
  }
}
