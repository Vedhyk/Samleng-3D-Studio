import { normalizeKhmer, polishKhmerDialogue } from '../src/lib/khmerNormalizer.js'
import { countKhmerSyllables } from '../src/lib/lipSyncMatcher.js'
import { buildTranslationGlossary } from '../scripts/pipeline/contextual_translate.mjs'

export const DEFAULT_DRAMA_GLOSSARY = [
  ['少帅', 'លោកមេទ័ពវ័យក្មេង'],
  ['总裁', 'លោកប្រធាន'],
  ['夫人', 'លោកជំទាវ'],
  ['会长', 'ប្រធានសមាគម'],
  ['师父', 'លោកគ្រូ'],
  ['老子', 'អញ'],
  ['治安官', 'មន្ត្រីសន្តិសុខ'],
  ['狙击手', 'អ្នកបាញ់ស៊ីប'],
  ['地下黑拳', 'សង្វៀនប្រដាល់ងងឹត'],
  ['外国佬', 'អាបរទេស'],
  ['有意思', 'គួរឱ្យចាប់អារម្មណ៍'],
  ['小姐', 'អ្នកនាង'],
  ['公子', 'អ្នកប្រុស'],
  ['争取时间', 'ពន្យារពេល'],
  ['能救一个是一个', 'ជួយបានប៉ុណ្ណាយកប៉ុណ្ណឹង'],
  ['逃命', 'រត់យករួចខ្លួន'],
  ['挡枪', 'បាំងគ្រាប់'],
  ['放人', 'លែងមនុស្ស'],
  ['大风浪', 'ខ្យល់ព្យុះធំ'],
  ['得以保全', 'រួចផុតពីគ្រោះថ្នាក់'],
  ['解决危机', 'ដោះស្រាយវិបត្តិ'],
  ['功劳', 'គុណសម្បត្តិ'],
  ['不认可', 'មិនទទួលស្គាល់'],
  ['老大', 'មេ'],
  ['老爹', 'ប៉ា'],
  ['就不错了', 'ក៏បុណ្យណាស់ហើយ'],
  ['倒贴钱', 'ចេញលុយថែម'],
  ['找事', 'រករឿង'],
  ['保护费', 'លុយកាង'],
  ['本来想', 'ដំបូងថា'],
  ['既然', 'បើ'],
  ['什么意思', 'មានន័យថាម៉េច'],
  ['班主任', 'គ្រូបន្ទុកថ្នាក់'],
  ['精神不对', 'ស្មារតីមិនប្រក្រតី'],
  ['主动求饶', 'សុំអង្វរ'],
  ['到底是什么人', 'ជានរណាឱ្យប្រាកដ'],
  ['什么关系', 'ត្រូវជាអ្វីនឹងគ្នា'],
  ['保镖', 'អង្គរក្ស'],
  ['人质', 'ចំណាប់ខ្មាំង'],
  ['怎么回事', 'មានរឿងអី'],
  ['别动', 'កុំកម្រើក'],
  ['闭嘴', 'បិទមាត់'],
  ['放手', 'លែងដៃ']
]

export const SHORT_ZH_INTERJECTIONS = {
  '对': 'ត្រូវហើយ។',
  '是': 'បាទ។',
  '好': 'ល្អ។',
  '哼': 'ហ៊ឹស!',
  '啊': 'អ្ហា!',
  '哦': 'អូ!',
  '嗯': 'អឹម។',
  '走': 'ទៅ!',
  '我': 'ខ្ញុំ?',
  '你': 'ឯង?',
  '什么': 'ស្អីគេ?',
  '真的': 'មែនហ្អេស?'
}

export function buildGlossaryLines(sceneContext = {}, sourceCorpus = '') {
  const sceneGlossary = buildTranslationGlossary(sceneContext)
    .map(line => line.replace(/^- /, '').replace(/\s*→\s*/, ' 翻译成 '))
    .filter(Boolean)
  const seenTerms = new Set(sceneGlossary.map(g => g.split(' 翻译成 ')[0]?.trim()))
  const corpus = String(sourceCorpus || '')
  const dramaTerms = DEFAULT_DRAMA_GLOSSARY
    .filter(([src]) => !seenTerms.has(src) && (!corpus || corpus.includes(src)))
    .map(([src, dst]) => `${src} 翻译成 ${dst}`)
  return [...sceneGlossary, ...dramaTerms]
}

export function buildHyMt3SinglePrompt(sourceText, sceneContext = {}, options = {}) {
  const cleanSource = String(sourceText || '').replace(/\r?\n+/g, ' ').trim()
  const glossaryBlock = buildGlossaryLines(sceneContext, cleanSource)
  const prevLines = Array.isArray(options.prevLines) ? options.prevLines.filter(Boolean).slice(-3) : []
  const sceneNote = String(sceneContext?.sceneDescription || sceneContext?.summary || '').trim()
  const contextLines = [...(sceneNote ? [sceneNote] : []), ...prevLines]

  if (options.minimal) {
    const polarityNote = options.preserveAffirmative ? '（注意保持肯定句原意，绝对不要添加否定词）' : ''
    return `将以下文本翻译为高棉语${polarityNote}，注意只需要输出翻译后的结果，不要额外解释：\n\n${cleanSource}`
  }

  return [
    ...(glossaryBlock.length ? ['参考下面的翻译：', ...glossaryBlock] : []),
    ...(contextLines.length ? ['上文语境（仅作参考，不要翻译上文）：', ...contextLines] : []),
    contextLines.length
      ? '参考上面的信息，把下面的文本翻译成高棉语，注意不需要翻译上文，只需要输出自然口语化的高棉语翻译结果，不要额外解释：'
      : '请将以下电影台词准确自然地翻译为高棉语（避免逐字生硬直译），只需要输出翻译后的结果，不要额外解释：',
    cleanSource
  ].join('\n')
}

export function buildHyMt3BatchPrompt(cues, sceneContext = {}, options = {}) {
  const packedLines = cues.map((c, idx) => {
    const gTag = c.gender === 'male' ? '|男' : (c.gender === 'female' ? '|女' : '')
    const roleTag = c.role ? `|${String(c.role).replace(/[\[\]|]/g, '').slice(0, 24)}` : ''
    return `[${c.id || `c${idx + 1}`}${gTag}${roleTag}] ${String(c.source || '').replace(/\r?\n+/g, ' ').trim()}`
  })
  const glossaryBlock = buildGlossaryLines(sceneContext, packedLines.join('\n'))
  const prevLines = Array.isArray(options.prevLines) ? options.prevLines.filter(Boolean).slice(-3) : []
  const nextLine = String(options.nextLine || '').trim()
  const sceneNote = String(sceneContext?.sceneDescription || sceneContext?.summary || '').trim()
  const contextLines = [...(sceneNote ? [sceneNote] : []), ...prevLines, ...(nextLine ? [`下文：${nextLine}`] : [])]

  const packed = packedLines.join('\n')

  return [
    ...(glossaryBlock.length ? ['参考下面的翻译：', ...glossaryBlock] : []),
    ...(contextLines.length ? ['上文语境（仅作参考，不要翻译上文）：', ...contextLines] : []),
    '参考上面的信息，请将以下带编号的电影台词翻译为极简短、自然口语化的高棉语配音台词（用地道口语，不要书面语如“ដើមឡើយ/ដោយសារ”，去掉多余书面虚词以便符合配音时长，保持肯定/否定极性及称呼对象不变如对哥称បង勿用អូន，绝对不要保留汉字或英文逗号）。示范：\n[ex1|女] 他们要逃命。 => [ex1] ពួកវាចង់រត់យករួចខ្លួន។\n[ex2|男] 钱和车可以争取时间。 => [ex2] លុយនិងឡានអាចពន្យារពេលបាន។\n[ex3|男] 没问你要钱就不错了。 => [ex3] មិនទារលុយពីឯងវិញ ក៏បុណ្យណាស់ហើយ។\n[ex4|男] 本来想先去那边，既然你找事就从你开始。 => [ex4] ដំបូងថាទៅខាងនោះសិន តែបើឯងរករឿងអញ្ចឹង ចាប់ពីឯងមុនហ្មង។\n你必须在译文中保留每行开头的 `[id]` 编号分隔符（去掉性别和角色标签），绝对不可遗漏或更改编号。只需要输出翻译结果：',
    packed
  ].join('\n')
}

export function buildHyMt3CompactPrompt(cues) {
  const packed = cues
    .map((c, idx) => {
      const maxChars = Math.max(8, Math.floor((c.targetMs || 1500) / 75))
      return `[${c.id || `c${idx + 1}`}|<= ${maxChars}字] ${String(c.khmer || c.source || '').replace(/\r?\n+/g, ' ').trim()}`
    })
    .join('\n')
  return [
    '请将以下高棉语(Khmer)配音台词改写为更简短自然的口语表达，保留核心意思和否定词，严格控制字数以便在限定时长内说完。必须保留每行开头的 `[id]` 编号（去掉`|<=...`），只输出改写后的 `[id] 高棉语`：',
    packed
  ].join('\n')
}

const KHMER_DIGITS = ['០', '១', '២', '៣', '៤', '៥', '៦', '៧', '៨', '៩']

export function polishKhmerDramaLine(text) {
  let out = String(text || '')
    .replace(/<\/?target>/gi, '')
    .replace(/^(?:\[[^\]]+\]|c\d+|seg_\d+|cue_\d+)\s*(?:\[id\]\s*)?/i, '')
    .replace(/\]\s*/g, '')
    .replace(/^["'«»“”]+|["'«»“”]+$/g, '')
    .replace(/សម្លាប់([^\s។!?]+?)(?:ឲ្យ|ឱ្យ)ស្លាប់/gu, 'សម្លាប់$1')
    .replace(/(?:^|(?<=[។!?]\s*))សិន(?=ត្រូវ|\p{Script=Khmer})/gu, '')
    .replace(/មុនបំផុត/gu, 'សិន')
    .replace(/សុទ្ធតែកំពុង/gu, 'កំពុង')
    .replace(/ត្រូវបាន/gu, '')
    .replace(/ដើម្បីអាច/gu, 'ដើម្បី')
    .replace(/នៅក្នុងពេល/gu, 'ពេល')
    .replace(/ដើមឡើយ/gu, 'ដំបូង')
    .replace(/ដោយសារ([^\s។!?][^។!?]{1,60}?)ម្ល៉េះ/gu, 'បើ$1អញ្ចឹង')
    .replace(/មិនសួរ([^\s។!?]+)យកលុយ/gu, 'មិនទារលុយពី$1')
    .replace(/ស្ថានចិត្ត/gu, 'ស្មារតី')
    .replace(/គ្រូបង្រៀនថែទាំ(?:ខ្ញុំ)?/gu, 'គ្រូបន្ទុកថ្នាក់')
    .replace(/(?<!ត្រូវ)ជាអ្វីគ្នា/gu, 'ត្រូវជាអ្វីនឹងគ្នា')
    .replace(/សុំលែងទោសដោយខ្លួនឯង/gu, 'សុំអង្វរ')
    .replace(/\d/g, d => KHMER_DIGITS[Number(d)])
    .replace(/\s{2,}/g, ' ')
    .trim()
  return polishKhmerDialogue(out)
}

export function hasPolarityFlip(sourceText, khmerText) {
  const src = String(sourceText || '').trim()
  const km = String(khmerText || '').trim()
  if (!src || !km || !/[\u4e00-\u9fff]/.test(src)) return false
  const srcHasNegation = /[不没別别无非勿莫未]|难道|怎么可能|岂/.test(src)
  if (srcHasNegation) return false
  return /(?:មិន|អត់|ពុំ)[^\n។!?]{1,40}ទេ/u.test(km)
}

export function cleanSingleHyMt3Response(rawContent) {
  const firstNonEmpty = String(rawContent || '')
    .split(/\r?\n/)
    .map(l => l.trim())
    .filter(Boolean)
    .join(' ')
  return polishKhmerDramaLine(firstNonEmpty)
}

export function parseHyMt3BatchLines(rawContent, cues) {
  const raw = String(rawContent || '').trim()
  if (raw.startsWith('{') || raw.startsWith('[')) {
    try {
      const parsedJson = JSON.parse(raw)
      const arr = Array.isArray(parsedJson) ? parsedJson : parsedJson?.lines
      if (Array.isArray(arr) && arr.length > 0) {
        const jsonById = new Map()
        const jsonPos = []
        for (const item of arr) {
          if (!item || typeof item !== 'object') continue
          const km = polishKhmerDramaLine(item.khmer || item.text || '')
          if (item.id != null) jsonById.set(String(item.id).trim(), km)
          jsonPos.push(km)
        }
        return cues.map((cue, idx) => {
          const id = cue.id || `c${idx + 1}`
          return jsonById.get(id) || jsonPos[idx] || ''
        })
      }
    } catch {}
  }

  const lines = raw
    .split(/\r?\n/)
    .map(l => l.trim())
    .filter(Boolean)

  const byId = new Map()
  const positional = []
  const tagRe = /^\[([^\]]+)\]\s*(.+)$/

  for (const line of lines) {
    const echoed = line.match(/^(?:\[([^\]]+)\]|(\S+))\s+\[id\]\s+(.+)$/i)
    if (echoed && cues.some(cue => cue.id === (echoed[1] || echoed[2]))) {
      const text = polishKhmerDramaLine(echoed[3])
      byId.set(echoed[1] || echoed[2], text)
      positional.push(text)
      continue
    }
    const match = line.match(tagRe)
    if (match) {
      const text = polishKhmerDramaLine(match[2])
      byId.set(match[1].trim(), text)
      positional.push(text)
    } else {
      positional.push(polishKhmerDramaLine(line))
    }
  }

  return cues.map((cue, idx) => {
    const id = cue.id || `c${idx + 1}`
    return byId.get(id) || positional[idx] || ''
  })
}

export function getKhmerOverrunRatio(text, targetMs) {
  const clean = normalizeKhmer(String(text || '').trim())
  if (!clean || !targetMs || targetMs <= 0) return 0
  const slotSec = Math.max(0.3, targetMs / 1000)
  return (countKhmerSyllables(clean) * 0.185) / slotSec
}

export function compactKhmerForSlot(text, targetMs, maxOverrunRatio = 1.15) {
  const clean = normalizeKhmer(String(text || '').trim())
  if (getKhmerOverrunRatio(clean, targetMs) <= maxOverrunRatio) return clean

  const trimmed = clean
    .replace(/^(?:ប៉ុន្តែ|ដូច្នេះ|ហើយ)\s*/u, '')
    .replace(/^(?:សូម|តើ|ហេតុអ្វី|ពួកឯង|អ្នកទាំងអស់គ្នា)\s*/u, '')
    .replace(/\s*(?:ជាមុនសិន|ផងហ្នឹង|ទៅណា|ដឹងទេ|មែនទេ|ហ្នឹងណា)\?*$/u, m => (m.includes('?') ? '?' : ''))
    .replace(/\s{2,}/g, ' ')
    .trim()
  return normalizeKhmer(trimmed || clean)
}

export async function mapWithConcurrency(items, concurrency, fn) {
  const results = new Array(items.length)
  let nextIdx = 0
  const workers = Array.from({ length: Math.min(concurrency, items.length) }, async () => {
    while (nextIdx < items.length) {
      const idx = nextIdx++
      results[idx] = await fn(items[idx], idx)
    }
  })
  await Promise.all(workers)
  return results
}

export function buildMicroBatches(items, batchSize, maxCharsPerBatch = 480) {
  const batches = []
  let i = 0
  while (i < items.length) {
    const startIdx = i
    const chunk = []
    let chars = 0
    while (i < items.length && chunk.length < batchSize) {
      const len = String(items[i]?.source || items[i]?.text || items[i]?.khmer || '').length
      if (chunk.length > 0 && chars + len > maxCharsPerBatch) break
      chunk.push(items[i])
      chars += len
      i++
    }
    batches.push({ startIdx, chunk })
  }
  return batches
}
