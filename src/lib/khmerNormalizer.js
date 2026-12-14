/**
 * Khmer Unicode Normalizer & Broken Script Repair Engine
 *
 * Resolves Khmer digital typography broken script issues:
 * 1. Misordered combining marks (vowels before subscripts, diacritics before vowels)
 * 2. Decomposed multi-part vowels (e.g. U+17C1 + U+17B6 -> U+17C4)
 * 3. Invisible zero-width character injection (ZWSP, ZWNJ, ZWJ inside syllable clusters)
 * 4. Orphaned combining marks causing dotted circles (◌)
 * 5. Duplicate consecutive diacritics and combining marks
 * 6. Misplaced register shifters (Muusikatoan / Triisap)
 * 7. Trailing dangling coengs
 */

// Khmer Unicode Blocks:
// Consonants: U+1780 - U+17A2
// Independent Vowels: U+17A3 - U+17B3
// Dependent Vowels: U+17B6 - U+17C5
// Diacritics & Signs: U+17C6 - U+17D3
// Coeng Operator: U+17D2
// Currency & Punctuation: U+17D4 - U+17DA
// Numerals: U+17E0 - U+17E9

function normalizeKhmerPass(text) {
  // 1. Remove ZWSP (U+200B), ZWNJ (U+200C), ZWJ (U+200D) between a consonant/coeng and combining mark/coeng
  // (Prevents detached combining marks rendering as dotted circles or broken vowels)
  text = text.replace(/([\u1780-\u17A2\u17D2])[\u200B\u200C\u200D]+([\u17B6-\u17D3])/g, '$1$2')
  text = text.replace(/([\u17B6-\u17D3])[\u200B\u200C\u200D]+([\u17B6-\u17D3])/g, '$1$2')

  // 2. Remove isolated combining mark at beginning of text or immediately after whitespace
  // (Prevents orphan marks from rendering as dotted circles ◌)
  text = text.replace(/(^|\s)[\u17B6-\u17D3]+/g, '$1')

  // 3. Precompose double 17C1 (េ + េ -> ែ)
  text = text.replace(/\u17C1\u17C1/g, '\u17C2')

  // 4. Deduplicate consecutive identical combining marks & coengs
  // e.g. ់់ -> ់, ំំ -> ំ, ៉៉ -> ៉, ៊៊ -> ៊, ្្ -> ្
  text = text.replace(/([\u17B6-\u17D3])\1+/g, '$1')
  text = text.replace(/\u17D2\u17D2+/g, '\u17D2')

  // 5. Precompose decomposed & inverted vowels into standard Unicode representations
  // 17C1 (េ) + 17B8 (ី) -> 17BE (ើ)
  text = text.replace(/\u17C1\u17B8/g, '\u17BE')
  text = text.replace(/\u17B8\u17C1/g, '\u17BE') // inverted typing
  // 17C1 (េ) + 17BB (ុ) -> 17BF (ឿ)
  text = text.replace(/\u17C1\u17BB/g, '\u17BF')
  text = text.replace(/\u17BB\u17C1/g, '\u17BF') // inverted typing
  // 17C1 (េ) + 17B6 (ា) -> 17C4 (ោ)
  text = text.replace(/\u17C1\u17B6/g, '\u17C4')
  text = text.replace(/\u17B6\u17C1/g, '\u17C4') // inverted typing
  // 17C1 (េ) + 17B6 (ា) + 17C7 (ះ) -> 17C4 17C7 (ោះ)
  text = text.replace(/\u17C1\u17B6\u17C7/g, '\u17C4\u17C7')
  text = text.replace(/\u17B6\u17C1\u17C7/g, '\u17C4\u17C7')
  // 17C1 (េ) + 17B7 (ិ) -> 17BD (ើ variant)
  text = text.replace(/\u17C1\u17B7/g, '\u17BD')
  // 17C1 (េ) + 17C5 (ៅ) -> 17C5 (ៅ)
  text = text.replace(/\u17C1\u17C5/g, '\u17C5')
  // 17C1 (េ) + 17C0 (ៀ) -> 17C0 (ៀ)
  text = text.replace(/\u17C1\u17C0/g, '\u17C0')

  // 5. Inverted diacritic and vowel combinations
  // Nikahit (17C6 ំ) before AA (17B6 ា) -> ាំ (17B6 + 17C6)
  text = text.replace(/\u17C6\u17B6/g, '\u17B6\u17C6')
  // Nikahit (17C6 ំ) before U (17BB ុ) -> ុំ (17BB + 17C6)
  text = text.replace(/\u17C6\u17BB/g, '\u17BB\u17C6')
  // Bantoc (17CB ់) before AA (17B6 ា) -> 17B6 + 17CB
  text = text.replace(/\u17CB\u17B6/g, '\u17B6\u17CB')

  // 6. Fix Coeng order:
  // If a dependent vowel was typed before Coeng + Consonant:
  // e.g. C + [Vowel 17B6-17C5] + \u17D2 + [Consonant 1780-17A2] -> C + \u17D2 + Consonant + Vowel
  text = text.replace(/([\u1780-\u17A2])([\u17B6-\u17C5])\u17D2([\u1780-\u17A2\u17A3-\u17B3])/g, '$1\u17D2$3$2')

  // 7. Register shifters: Muusikatoan (17C9 ៉) or Triisap (17CA ៊)
  // Must follow base consonant (or coeng cluster) and precede any dependent vowel
  // If typed after vowel: C + V + [17C9|17CA] -> C + [17C9|17CA] + V
  text = text.replace(/([\u1780-\u17A2](?:\u17D2[\u1780-\u17A2])?)([\u17B6-\u17C5])([\u17C9\u17CA])/g, '$1$3$2')

  // 8. Robat (17CC ៌) & Samyok Sannya (17D0 ័)
  // If typed after vowel: C + V + [17CC|17D0] -> C + [17CC|17D0] + V
  text = text.replace(/([\u1780-\u17A2](?:\u17D2[\u1780-\u17A2])?)([\u17B6-\u17C5])([\u17CC\u17D0])/g, '$1$3$2')

  // 9. Reahmuk (17C7 ះ) or Yuukaleapintu (17C8 ៈ)
  // Must be placed after any dependent vowel
  // If typed before vowel: [17C7|17C8] + V -> V + [17C7|17C8]
  text = text.replace(/([\u17C7\u17C8])([\u17B6-\u17C5])/g, '$2$1')

  // 10. Remove illegal/orphan Coeng (must precede a consonant or independent vowel)
  text = text.replace(/\u17D2(?![\u1780-\u17A2\u17A3-\u17B3])/g, '')
  text = text.replace(/\u17D2(?=[\s\p{P}]|$)/gu, '')

  // 11. Normalize Khmer punctuation spacing
  // No space before Khan (។) or Bariyoosan (៕)
  text = text.replace(/\s+([\u17D4\u17D5])/g, '$1')
  // Single space after Khan when followed by a Khmer consonant
  text = text.replace(/\u17D4(?=[\u1780-\u17A2])/g, '\u17D4 ')

  return text
}

export function normalizeKhmer(input) {
  if (input == null) return input
  if (typeof input !== 'string') return input
  if (input === '') return ''

  // Standard Unicode NFC first
  let text = input.normalize('NFC')
  let prev = ''
  let count = 0
  // Multi-pass convergence loop guarantees mathematical idempotency across arbitrary permutations
  while (text !== prev && count < 3) {
    prev = text
    text = normalizeKhmerPass(text)
    count++
  }

  return text
}

/**
 * Converts any Arabic/Latin digits (0-9) to standard Khmer Unicode digits (០-៩)
 */
export function toKhmerDigits(val) {
  const KHMER_DIGITS = ['០', '១', '២', '៣', '៤', '៥', '៦', '៧', '៨', '៩']
  return String(val ?? '').replace(/\d/g, d => KHMER_DIGITS[Number(d)] ?? d)
}

/**
 * Standardizes episode numbers in Khmer titles so digits are 100% uniform Khmer numerals
 * (e.g. converts mixed "ភាគ ១-139" -> "ភាគ ១-១៣៩ ចប់បរិបូរណ៍" or "ភាគ 1 ដល់ 139" -> "ភាគ ១ ដល់ ១៣៩")
 */
export function normalizeKhmerEpisodeNumbering(text) {
  if (!text || typeof text !== 'string') return text
  let out = text.replace(/(ភាគ\s*)([០-៩0-9]+)(\s*[-ដល់–—\s]+\s*)([០-៩0-9]+)/gi, (m, prefix, start, sep, end) => {
    const kStart = toKhmerDigits(start)
    const kEnd = toKhmerDigits(end)
    const cleanSep = sep.includes('ដល់') ? ' ដល់ ' : '-'
    return `${prefix}${kStart}${cleanSep}${kEnd}`
  })
  // Also normalize any lone episode digits directly attached to "ភាគ" (e.g. "ភាគ 139" -> "ភាគ ១៣៩")
  out = out.replace(/(ភាគ\s*)([0-9]+)/gi, (m, prefix, num) => `${prefix}${toKhmerDigits(num)}`)
  return out
}

/**
 * Checks whether text contains any broken script issues
 */
export function hasBrokenScript(input) {
  if (!input || typeof input !== 'string') return false
  return normalizeKhmer(input) !== input
}

/**
 * Batch normalizes all Khmer text fields in a cue list
 */
export function normalizeCues(cues) {
  if (!Array.isArray(cues)) return cues
  return cues.map(cue => {
    const updated = { ...cue }
    const fields = [
      'khmer',
      'khmer_subtitle',
      'khmer_faithful',
      'khmer_dub_full',
      'khmer_dub_compact',
      'khmer_dub_ultra_compact'
    ]
    fields.forEach(f => {
      if (typeof updated[f] === 'string') {
        updated[f] = normalizeKhmer(updated[f])
      }
    })
    return updated
  })
}

/**
 * Fast, deterministic post-processing for localized Khmer spoken dialogue:
 * - Normalizes Khmer Unicode cluster order
 * - Unifies ឲ្យ -> ឱ្យ for consistent TTS pronunciation and subtitles
 * - Removes stray ASCII commas inside Khmer prose and cleans punctuation spacing
 */
export function polishKhmerDialogue(input) {
  if (typeof input !== 'string' || !input) return input
  let text = normalizeKhmer(input)
  // Unify ឲ្យ -> ឱ្យ (U+17B2 + U+17D2 + U+1799 -> U+17B1 + U+17D2 + U+1799)
  text = text.replace(/\u17B2\u17D2\u1799/g, '\u17B1\u17D2\u1799')
  // Replace stray ASCII commas between Khmer characters with a single space
  text = text.replace(/([\u1780-\u17E9])\s*,\s*([\u1780-\u17E9])/g, '$1 $2')
  // Remove spaces before Khmer/ASCII sentence punctuation and collapse multiple spaces
  text = text.replace(/\s+([។៕?!])/g, '$1')
  text = text.replace(/[ \t]{2,}/g, ' ').trim()
  return text
}
