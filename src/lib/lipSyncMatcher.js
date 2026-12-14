/**
 * Studio Lip-Sync Fitting & Syllable Phonation Engine for Khmer Localization
 * 
 * Accurately calculates Khmer syllable counts, detects bilabial mouth closures (ប, ព, ភ, ម),
 * and scores duration alignment against original actor speech intervals (lip-flap matching).
 */

// Khmer Unicode ranges
// Consonants: \u1780 - \u17A2
// Independent Vowels: \u17A3 - \u17B3
// Inherent/Dependent Vowels: \u17B6 - \u17C5
// Coeng (Subscript sign): \u17D2
// Diacritics/Signs: \u17C6 - \u17D1, \u17D3
// Numerals: \u17E0 - \u17E9

import { isNativeAccelerationEnabled } from './nativeAcceleration.js'

const KHMER_CONSONANTS = /[\u1780-\u17A2]/g
const KHMER_INDEPENDENT_VOWELS = /[\u17A3-\u17B3]/g
const KHMER_BILABIALS = /[បពភម]/g // Full lip closure phonemes (B, P, Ph, M)
const COENG = '\u17D2'

// Long vowels & open diphthongs (phonologically long duration, high compression elasticity)
const KHMER_LONG_VOWELS = /[\u17B6\u17B8\u17BA\u17BC\u17BE\u17BF\u17C0\u17C1\u17C4\u17C5]/g

// Short vowels & diacritics (inherently brief duration, low compression elasticity)
const KHMER_SHORT_VOWELS = /[\u17B7\u17B9\u17BB\u17C2\u17C3\u17C6\u17C7\u17C8\u17CB\u17CD]/g

// Unvoiced initial & coda stops that require acoustic/silence guards (ក, ច, ដ, ត, ប)
const KHMER_STOPS = /[កចដតប]/g

/**
 * Perform detailed phonetic analysis of Khmer text for speech synthesis and lip-sync fitting.
 * Identifies syllable count, bilabial closures, vowel length distributions, and compressibility.
 *
 * @param {string} text
 * @returns {Object} Phonetic profile
 */
export function analyzeKhmerPhonetics(text) {
  if (!text || typeof text !== 'string') {
    return {
      syllableCount: 0,
      bilabialCount: 0,
      longVowelCount: 0,
      shortVowelCount: 0,
      stopCount: 0,
      compressibleWeight: 1.0,
      maxSafeSpeed: 1.15
    }
  }

  const syllableCount = countKhmerSyllables(text)
  const bilabialCount = detectBilabialClosures(text)
  const longMatches = text.match(KHMER_LONG_VOWELS) || []
  const shortMatches = text.match(KHMER_SHORT_VOWELS) || []
  const stopMatches = text.match(KHMER_STOPS) || []

  const longVowelCount = longMatches.length
  const shortVowelCount = shortMatches.length
  const stopCount = stopMatches.length

  // Calculate compressibility weight (ratio of flexible long vowels vs rigid stops/short vowels)
  // High compressibility (> 1.05) means syllables have long open vowels that can comfortably speed up
  // Low compressibility (< 0.95) means sentence has many stops/short vowels that distort if sped up
  const vowelRatio = syllableCount > 0 ? (longVowelCount - shortVowelCount * 0.5) / syllableCount : 0
  const compressibleWeight = Number(Math.max(0.7, Math.min(1.4, 1.0 + vowelRatio * 0.3)).toFixed(2))

  // Safe speed limit based on phonetic elasticity:
  // Sentences rich in long vowels can compress up to 1.28x without sounding robotic;
  // Dense stop-heavy sentences clip if pushed beyond 1.12x.
  const maxSafeSpeed = Number(Math.min(1.30, Math.max(1.10, 1.12 * compressibleWeight)).toFixed(2))

  return {
    syllableCount,
    bilabialCount,
    longVowelCount,
    shortVowelCount,
    stopCount,
    compressibleWeight,
    maxSafeSpeed
  }
}

/**
 * Count the approximate number of syllables in a Khmer phrase.
 * In Khmer phonology, a syllable typically starts with a base consonant (not preceded by Coeng)
 * or an independent vowel.
 * @param {string} text 
 * @returns {number}
 */
export function countKhmerSyllables(text) {
  if (!text || typeof text !== 'string') return 0
  const clean = text.trim()
  if (!clean) return 0

  let syllables = 0
  let inKhmerWord = false

  for (let i = 0; i < clean.length; i++) {
    const char = clean[i]
    const code = char.charCodeAt(0)

    // Check if independent vowel
    if (code >= 0x17A3 && code <= 0x17B3) {
      syllables++
      inKhmerWord = true
      continue
    }

    // Check if consonant
    if (code >= 0x1780 && code <= 0x17A2) {
      // If preceded by Coeng (Subscript marker), it is a cluster consonant (not a new syllable onset)
      const prevChar = i > 0 ? clean[i - 1] : ''
      if (prevChar === COENG) {
        // Subscript consonant, belongs to current syllable
        continue
      }
      syllables++
      inKhmerWord = true
      continue
    }

    // Non-Khmer Latin word support (fallback)
    if (/[a-zA-Z0-9]/.test(char)) {
      if (!inKhmerWord) {
        syllables++
        inKhmerWord = true
      }
    } else if (/\s|[\u17D4\u17D5!?,.]/.test(char)) {
      inKhmerWord = false
    }
  }

  return Math.max(1, syllables)
}

/**
 * Detect bilabial consonants (ប, ព, ភ, ម) requiring full lip closure
 * Useful for matching visible actor mouth closures in close-up shots.
 * @param {string} text 
 * @returns {number}
 */
export function detectBilabialClosures(text) {
  if (!text) return 0
  const matches = text.match(KHMER_BILABIALS)
  return matches ? matches.length : 0
}

/**
 * Calculate Lip-Sync Match metrics against target slot duration
 * Average conversational Khmer speech rate: ~180ms per syllable (5.5 syllables/sec)
 * Fast/Urgent speech: ~140ms per syllable (7 syllables/sec)
 * Slow/Deliberate speech: ~250ms per syllable (4 syllables/sec)
 * 
 * @param {string} khmerText 
 * @param {number} slotDurationMs Duration of the video speech interval in ms
 * @param {string} pacing 'natural' | 'urgent' | 'dramatic'
 * @param {number} speed Audio speech speed multiplier (default 1.0)
 */
export function calculateLipSyncFit(khmerText, slotDurationMs = 2000, pacing = 'natural', speed = 1.0) {
  const safeSlotMs = Math.max(300, slotDurationMs)
  const syllables = countKhmerSyllables(khmerText)
  const bilabials = detectBilabialClosures(khmerText)

  const msPerSyllable = pacing === 'urgent' ? 145 : pacing === 'dramatic' ? 240 : 185
  const rawDurationMs = Math.round(syllables * msPerSyllable)
  const numSpeed = Number(speed) > 0 ? Number(speed) : 1.0
  const estimatedDurationMs = Math.round(rawDurationMs / numSpeed)
  const ratio = estimatedDurationMs / safeSlotMs

  let score = 100
  let status = 'optimal' // 'optimal' | 'mild_overrun' | 'severe_overrun' | 'underrun'
  let label = 'Estimated duration fits'
  let color = '#7bc9a6' // mint

  if (ratio > 1.25) {
    status = 'severe_overrun'
    score = Math.max(30, Math.round(100 - (ratio - 1.0) * 120))
    label = `Major Overrun (+${Math.round((ratio - 1) * 100)}%)`
    color = '#ff7b72' // red
  } else if (ratio > 1.08) {
    status = 'mild_overrun'
    score = Math.round(100 - (ratio - 1.0) * 100)
    label = `Mild Overrun (+${Math.round((ratio - 1) * 100)}%)`
    color = '#efb84e' // amber
  } else if (ratio < 0.70) {
    status = 'underrun'
    score = Math.round(100 - (1.0 - ratio) * 70)
    label = `Underrun (-${Math.round((1 - ratio) * 100)}%)`
    color = '#38bdf8' // sky blue
  }

  const phonetics = analyzeKhmerPhonetics(khmerText)

  return {
    syllableCount: syllables,
    bilabialCount: bilabials,
    rawDurationMs,
    estimatedDurationMs,
    slotDurationMs: safeSlotMs,
    speed: numSpeed,
    ratio: Number(ratio.toFixed(2)),
    score: Math.min(100, Math.max(0, score)),
    status,
    label,
    color,
    idealSyllableTarget: Math.round((safeSlotMs * numSpeed) / msPerSyllable),
    phonetics
  }
}

/**
 * Phoneme-Aware Duration Fitting Algorithm
 * Calculates safe tempo compression without unnatural chipmunk distortion or consonant clipping.
 *
 * @param {string} khmerText
 * @param {number} slotDurationMs Available target video slot in ms
 * @param {string} [pacing] 'natural' | 'urgent' | 'dramatic'
 * @param {number} [currentSpeed] Current audio speed (default 1.0)
 * @returns {Object} Fitting recommendation
 */
export function calculatePhonemeAwareFit(khmerText, slotDurationMs = 2000, pacing = 'natural', currentSpeed = 1.0) {
  const baseFit = calculateLipSyncFit(khmerText, slotDurationMs, pacing, currentSpeed)
  const phonetics = baseFit.phonetics || analyzeKhmerPhonetics(khmerText)

  const ratio = baseFit.ratio
  let recommendedSpeed = 1.0
  let compressionRisk = 'none' // 'none' | 'low' | 'medium' | 'high'
  let suggestedAction = 'keep' // 'keep' | 'tempo_fit' | 'compact_variant' | 'ultra_compact_variant'

  if (ratio > 1.0) {
    if (ratio <= phonetics.maxSafeSpeed) {
      // Safely compress within phonetic capacity
      recommendedSpeed = Number(ratio.toFixed(2))
      compressionRisk = phonetics.compressibleWeight >= 1.0 ? 'low' : 'medium'
      suggestedAction = 'tempo_fit'
    } else if (ratio <= 1.25) {
      // Overrun exceeds safe phonetic speed -> clamp tempo to safe max and suggest compact
      recommendedSpeed = phonetics.maxSafeSpeed
      compressionRisk = 'medium'
      suggestedAction = 'compact_variant'
    } else {
      // Severe overrun -> recommend ultra-compact variant
      recommendedSpeed = phonetics.maxSafeSpeed
      compressionRisk = 'high'
      suggestedAction = 'ultra_compact_variant'
    }
  }

  return {
    ...baseFit,
    phonetics,
    recommendedSpeed,
    compressionRisk,
    suggestedAction,
    maxSafeSpeed: phonetics.maxSafeSpeed
  }
}

/**
 * Asynchronously analyze Khmer phonetics with native Rust acceleration if running in Tauri desktop.
 * Falls back transparently to JavaScript engine.
 * @param {string} text 
 * @returns {Promise<Object>}
 */
export async function analyzeKhmerPhoneticsNative(text) {
  const reference = analyzeKhmerPhonetics(text)
  const bridge = typeof window !== 'undefined' ? window.desktopAPI?.analyzeKhmerPhonetics : null

  // Native is an opt-out fast path: SAMLENG_NATIVE=0 / SAMLENG_DISABLE_NATIVE=1
  // (or setNativeAccelerationEnabled(false)) always runs the JS reference.
  if (!bridge || !isNativeAccelerationEnabled()) {
    return { ...reference, engine: 'js', nativeError: null }
  }

  try {
    const res = await bridge(text)
    if (res && typeof res.syllable_count === 'number') {
      return {
        syllableCount: res.syllable_count,
        bilabialCount: res.bilabial_count,
        longVowelCount: res.long_vowel_count,
        shortVowelCount: res.short_vowel_count,
        stopCount: res.stop_count,
        compressibleWeight: res.compressible_weight,
        maxSafeSpeed: res.max_safe_speed,
        engine: 'rust',
        nativeError: null
      }
    }
    return { ...reference, engine: 'js', nativeError: 'invalid-native-response' }
  } catch (error) {
    // Never fail a take because the port failed: report which engine ran and why
    // it fell back, so receipts can distinguish the two paths.
    return { ...reference, engine: 'js', nativeError: error?.message || 'native-invoke-failed' }
  }
}
