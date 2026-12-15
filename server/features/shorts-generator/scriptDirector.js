import {
  BEAT_STRUCTURE,
  ZACKD_STYLE_SPEC,
  snapShotTimings,
  validateShortsBlueprint
} from '../../../core/video/shortsBlueprint.js'
import { normalizeKhmer } from '../../../src/lib/khmerNormalizer.js'
import { MITM_ACTORS, buildMitmShots } from './mitmPreset.js'

function maybeNormalize(text, language) {
  const s = String(text || '').trim()
  return language === 'km' ? normalizeKhmer(s) : s
}

export function inferShotSize(shotType) {
  const t = String(shotType || '').toLowerCase()
  if (t.includes('cutaway')) return 'cutaway'
  if (t.includes('macro')) return 'macro'
  if (t.includes('wide') || t.includes('establishing')) return 'wide'
  if (t.includes('cu') || t.includes('close')) return 'closeup'
  return 'medium'
}

function withShotSizes(shots) {
  return shots.map((s) => (s.shotSize ? s : { ...s, shotSize: inferShotSize(s.shotType) }))
}

/**
 * Builds a high-craft deterministic 24-shot Zack D. Films 5-beat blueprint for any topic.
 * Used as a fast zero-latency baseline or when no LLM provider is configured.
 */
export function buildDeterministicBlueprint({ topic, language = 'en', brandTag = 'SAMLENG 3D' }) {
  const cleanTopic = maybeNormalize(topic || 'How a Zipper Actually Works', language)
  const isKm = language === 'km'
  const isMitm = !isKm && /man\s+in\s+the\s+middle|mitm/i.test(cleanTopic)

  const actors = isMitm
    ? MITM_ACTORS
    : [
      { name: isKm ? 'អ្នកប្រើ' : 'You', role: 'protagonist', color: '#2563EB', heroProp: 'blue_lever' },
      { name: isKm ? 'យន្តការ' : 'Mechanism', role: 'system', color: '#F97316', heroProp: 'orange_teeth' },
      { name: isKm ? 'ឧបសគ្គ' : 'Failure', role: 'antagonist', color: '#EC4899', heroProp: 'pink_jam' }
    ]

  const rawShots = isMitm
    ? buildMitmShots(brandTag)
    : (isKm ? buildKhmerTemplateShots(cleanTopic, brandTag) : buildEnglishTemplateShots(cleanTopic, brandTag))

  const shots = snapShotTimings(withShotSizes(rawShots))
  const blueprint = {
    id: `short-${Date.now().toString(36)}`,
    title: cleanTopic.slice(0, 60),
    topic: cleanTopic,
    language,
    brandTag,
    styleId: ZACKD_STYLE_SPEC.id,
    actors,
    shots
  }
  return { blueprint, validation: validateShortsBlueprint(blueprint) }
}

function buildEnglishTemplateShots(topic, brandTag) {
  return [
    { beat: 'hook', shotType: 'med_character', camera: 'slow_push', lighting: 'studio_teal', actor: 'You', prop: 'hero_object', sfx: 'whoosh_soft', narration: `You use this every single day.` },
    { beat: 'hook', shotType: 'macro_prop', camera: 'tight_cu', lighting: 'studio_teal', actor: 'Mechanism', prop: 'hero_object', sfx: 'click_sharp', narration: `But ${topic.toLowerCase()} hides a clever trick.` },
    { beat: 'failure', shotType: 'med_character', camera: 'front_34', lighting: 'studio_teal', actor: 'You', prop: 'blue_lever', sfx: 'tug_metal', narration: `If you try pulling it straight apart from the sides,` },
    { beat: 'failure', shotType: 'macro_prop', camera: 'tilt_down', lighting: 'studio_teal', actor: 'Failure', prop: 'pink_jam', sfx: 'rattle_stuck', narration: `it refuses to budge even under heavy force.` },
    { beat: 'failure', shotType: 'ots_cu', camera: 'follow', lighting: 'studio_teal', actor: 'You', prop: 'blue_lever', sfx: 'thud_soft', narration: `Most people assume it is just friction holding it.` },
    { beat: 'failure', shotType: 'macro_cutaway', camera: 'orbit_30', lighting: 'studio_teal', actor: 'Mechanism', prop: 'orange_teeth', sfx: 'whoosh_cutaway', narration: `But zoom inside and you see something clever.` },
    { beat: 'mechanism', shotType: 'macro_cutaway', camera: 'tight_cu', lighting: 'studio_teal', actor: 'Mechanism', prop: 'orange_teeth', sfx: 'click_snap', narration: `Each tiny tooth has a hidden hook on one side,` },
    { beat: 'mechanism', shotType: 'macro_prop', camera: 'slide_right', lighting: 'studio_teal', actor: 'Mechanism', prop: 'orange_teeth', sfx: 'clack_pair', narration: `and a matching hollow socket on the other.` },
    { beat: 'mechanism', shotType: 'med_2shot', camera: 'profile', lighting: 'studio_teal', actor: 'You', prop: 'blue_lever', sfx: 'slide_zip', narration: `When you pull the blue slider forward,` },
    { beat: 'mechanism', shotType: 'macro_cutaway', camera: 'top_cu', lighting: 'studio_teal', actor: 'Mechanism', prop: 'wedge_core', sfx: 'metal_glide', narration: `a Y-shaped wedge forces both sides together at an angle.` },
    { beat: 'mechanism', shotType: 'macro_prop', camera: 'tight_cu', lighting: 'studio_teal', actor: 'Mechanism', prop: 'orange_teeth', sfx: 'click_rapid', narration: `One by one, each hook drops cleanly into its socket.` },
    { beat: 'mechanism', shotType: 'high_cu', camera: 'top_34', lighting: 'studio_teal', actor: 'Mechanism', prop: `branded_housing:${brandTag}`, sfx: 'thud_lock', narration: `Once seated, sideways tension only locks them tighter.` },
    { beat: 'mechanism', shotType: 'med_character', camera: 'slight_push', lighting: 'studio_teal', actor: 'You', prop: 'blue_lever', sfx: 'click_confirm', narration: `Pull the slider back and the center wedge splits them.` },
    { beat: 'mechanism', shotType: 'macro_cutaway', camera: 'follow', lighting: 'studio_teal', actor: 'Mechanism', prop: 'orange_teeth', sfx: 'unzip_fast', narration: `Every hook lifts out in reverse order effortlessly.` },
    { beat: 'twist', shotType: 'mcu_reaction', camera: 'push_in', lighting: 'studio_teal', actor: 'Failure', prop: 'pink_jam', sfx: 'music_tense_hit', narration: `But there is one tiny flaw.` },
    { beat: 'twist', shotType: 'macro_prop', camera: 'fast_cut', lighting: 'studio_teal', actor: 'Failure', prop: 'pink_jam', sfx: 'snap_hard', narration: `If one thread gets caught inside the wedge,` },
    { beat: 'twist', shotType: 'macro_cutaway', camera: 'fast_cut', lighting: 'studio_teal', actor: 'Mechanism', prop: 'orange_teeth', sfx: 'crunch_jam', narration: `the angle shifts by less than a millimeter.` },
    { beat: 'twist', shotType: 'med_character', camera: 'quick_cut', lighting: 'studio_teal', actor: 'You', prop: 'blue_lever', sfx: 'tug_fail', narration: `You yank harder thinking it will break free,` },
    { beat: 'twist', shotType: 'macro_prop', camera: 'fast_cut', lighting: 'studio_teal', actor: 'Failure', prop: 'pink_jam', sfx: 'metal_bend', narration: `but pulling straight wedges the fabric even deeper.` },
    { beat: 'twist', shotType: 'macro_cutaway', camera: 'top_cu', lighting: 'studio_teal', actor: 'Mechanism', prop: 'orange_teeth', sfx: 'pop_misalign', narration: `That forces the teeth out of alignment permanently.` },
    { beat: 'reveal', shotType: 'med_dark', camera: 'slow_push', lighting: 'dark_reveal', actor: 'Mechanism', prop: 'real_world_cutaway', sfx: 'dark_synth_hit', narration: `This exact angled-wedge trick is why tiny metal hooks` },
    { beat: 'reveal', shotType: 'ots_cu', camera: 'orbit_15', lighting: 'dark_reveal', actor: 'Mechanism', prop: 'stress_meter', sfx: 'ui_chime', narration: `can hold over fifty pounds of sideways force,` },
    { beat: 'reveal', shotType: 'high_cu', camera: 'slow_push', lighting: 'dark_reveal', actor: 'You', prop: `branded_housing:${brandTag}`, sfx: 'final_sting', narration: `yet open in a split second with two fingers.` },
    { beat: 'outro', shotType: 'med_dark', camera: 'orbit_15', lighting: 'dark_reveal', actor: 'Mechanism', prop: `branded_housing:${brandTag}`, sfx: 'ui_chime', narration: `What everyday mechanism should we cut open next?` }
  ]
}

function buildKhmerTemplateShots(topic, brandTag) {
  const lines = [
    `អ្នកប្រើ ${topic} រាល់ថ្ងៃ ប៉ុន្តែមិនដឹងអាថ៌កំបាំងខាងក្នុង។`,
    'មើលពីក្រៅ វាហាក់ដូចជាសាមញ្ញណាស់។',
    'បើអ្នកសាកទាញវាត្រង់ៗចេញពីគ្នា',
    'វានឹងជាប់ណែន ទោះបីអ្នកប្រើកម្លាំងខ្លាំងក៏ដោយ។',
    'មនុស្សភាគច្រើនគិតថាវាគ្រាន់តែជាកម្លាំងកកិត។',
    'ប៉ុន្តែពេលពង្រីកមើលខាងក្នុង អ្នកនឹងឃើញភាពឆ្លាតវៃ។',
    'ធ្មេញតូចនីមួយៗមានទំពក់លាក់នៅម្ខាង',
    'និងរន្ធសម្រាប់ថ្ពក់នៅម្ខាងទៀត។',
    'ពេលអ្នករុញដងពណ៌ខៀវទៅមុខ',
    'ស្នូលរាងអក្សរ Y នឹងរុញភាគីទាំងពីរចូលគ្នាតាមមុំ។',
    'ធ្មេញនីមួយៗធ្លាក់ចូលគ្នាជាលំដាប់យ៉ាងស្អាត។',
    'ពេលជាប់ហើយ ការទាញចំហៀងកាន់តែធ្វើឱ្យវាណែន។',
    'ទាញដងត្រឡប់ក្រោយ ស្នូលកណ្តាលនឹងបំបែកវាចេញ។',
    'ទំពក់ទាំងអស់របូតចេញវិញយ៉ាងងាយស្រួល។',
    'ប៉ុន្តែមានចំណុចខ្សោយតូចមួយ។',
    'បើសរសៃអំបោះមួយជាប់ក្នុងស្នូលកណ្តាល',
    'មុំរបស់វានឹងល្អៀងតិចជាងមួយមីលីម៉ែត្រ។',
    'អ្នកខំទាញកាន់តែខ្លាំង ដោយគិតថាវានឹងរបូត',
    'ប៉ុន្តែវាកាន់តែរឹតអំបោះចូលជ្រៅថែមទៀត។',
    'នោះធ្វើឱ្យធ្មេញខូចជួរភ្លាមៗ។',
    'បច្ចេកទេសស្នូលមុំនេះហើយដែលធ្វើឱ្យទំពក់តូចៗ',
    'អាចទ្រាំកម្លាំងទាញចំហៀងបានយ៉ាងធ្ងន់',
    'ប៉ុន្តែអាចបើកវិញក្នុងមួយវិនាទីដោយម្រាមដៃពីរ។',
    'តើអ្នកចង់ឱ្យយើងវែកមើលគ្រឿងម៉ាស៊ីនអ្វីបន្ទាប់ទៀត?'
  ]
  const base = buildEnglishTemplateShots('this mechanism', brandTag)
  return base.map((shot, idx) => ({
    ...shot,
    narration: normalizeKhmer(lines[idx] || shot.narration)
  }))
}

/**
 * Generates a Zack D. Films 5-beat script + 22-26 shot blueprint using Samleng's LLM provider
 * when available, falling back to the deterministic template builder.
 */
export async function generateShortsBlueprint({
  topic,
  language = 'en',
  brandTag = 'SAMLENG 3D',
  referenceSummary = null,
  generateAiResponse = null
}) {
  if (typeof generateAiResponse !== 'function') {
    return buildDeterministicBlueprint({ topic, language, brandTag })
  }

  const prompt = [
    `You are a Zack D. Films 3D Shorts director. Create a 22-26 shot vertical Short blueprint about: "${topic}".`,
    `Language: ${language === 'km' ? 'Khmer (natural spoken Khmer)' : 'English (tight 2nd-person prose)'}.`,
    `Style rules: 45-70s total, 2.8-3.2 WPS, first cut <= 2.2s, zero slow intro, 6 beats (${BEAT_STRUCTURE.map((b) => b.id).join(' -> ')}),`,
    `never over-compress hooks or punchlines, end with a 2.5s "outro" beat (curiosity question or next-build CTA over "dark_reveal"),`,
    `alternate medium character shots with macro prop/cutaway inserts, color-code actors & props, and switch lighting to "dark_reveal" on the final reveal beat.`,
    referenceSummary ? `Reference pacing: ${referenceSummary.shotCount} shots, avg ${referenceSummary.avgShotSec}s.` : '',
    `Return ONLY valid JSON: { "title": "<=60 chars", "actors": [{"name","role","color","heroProp"}], "shots": [{"beat","shotType","camera","lighting","actor","prop","sfx","narration"}] }`
  ].filter(Boolean).join('\n')

  try {
    const raw = await generateAiResponse(prompt)
    const jsonMatch = String(raw || '').match(/\{[\s\S]*\}/)
    if (!jsonMatch) return buildDeterministicBlueprint({ topic, language, brandTag })
    const parsed = JSON.parse(jsonMatch[0])
    if (!Array.isArray(parsed.shots) || parsed.shots.length < 10) {
      return buildDeterministicBlueprint({ topic, language, brandTag })
    }
    const normalizedShots = withShotSizes(parsed.shots.map((s) => ({
      ...s,
      narration: maybeNormalize(s.narration, language)
    })))
    const blueprint = {
      id: `short-${Date.now().toString(36)}`,
      title: maybeNormalize(parsed.title || topic, language).slice(0, 60),
      topic: maybeNormalize(topic, language),
      language,
      brandTag,
      styleId: ZACKD_STYLE_SPEC.id,
      actors: Array.isArray(parsed.actors) && parsed.actors.length > 0 ? parsed.actors : [],
      shots: snapShotTimings(normalizedShots)
    }
    return { blueprint, validation: validateShortsBlueprint(blueprint), source: 'llm' }
  } catch {
    return buildDeterministicBlueprint({ topic, language, brandTag })
  }
}
