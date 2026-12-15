import { spawn } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { probeShortsCapabilities } from './referenceAnalyzer.js'

/**
 * Generates a declarative Sculta-Pipe DSL script for a Zack D. Films cutaway/hero prop.
 * Sculta (GPL-3.0) is invoked strictly as an external CLI subprocess (zero linking).
 *
 * Supported templates:
 * - 'cutaway_box' (default when cutaway=true): shelled housing + _cutter + color-coded core
 * - 'gear_assembly': involute gear + shaft + cutaway housing
 * - 'valve_bisect': pipe + bisect cross-section + internal ring
 * - 'hero_box': clean beveled hero prop
 */
export function generateScultaPropDsl({
  propName = 'lock_box',
  cutaway = true,
  template = null
} = {}) {
  const safeName = String(propName || 'hero_prop').replace(/[^a-zA-Z0-9_-]/g, '_')
  const resolvedTemplate = template || (cutaway ? 'cutaway_box' : 'hero_box')

  if (resolvedTemplate === 'gear_assembly') {
    return {
      propName: safeName,
      template: resolvedTemplate,
      dsl: [
        `# Auto-generated Sculta-Pipe mechanical gear assembly: ${safeName}`,
        `_cut_front = box(1.4, 0.9, 1.4) | move(0.35, -0.45, 0.0)`,
        `housing = box(1.8, 1.15, 1.1) | bevel("all", 0.05) | shell(0.08) | cut(_cut_front) | mat("steel_housing", color=(0.72, 0.75, 0.80), metallic=0.85, roughness=0.28) | pivot("base") | group("${safeName}/housing")`,
        `drive_gear = gear(14, module=0.055, h=0.22, bore=0.14) | mat("brass_gear", color=(0.88, 0.66, 0.24), metallic=0.92, roughness=0.22) | move(-0.26, 0.0, 0.0) | group("${safeName}/drive_gear")`,
        `pinion = gear(9, module=0.055, h=0.22, bore=0.10) | mat("copper_pinion", color=(0.85, 0.42, 0.25), metallic=0.90, roughness=0.25) | move(0.37, 0.0, 0.0) | group("${safeName}/pinion")`
      ].join('\n')
    }
  }

  if (resolvedTemplate === 'valve_bisect') {
    return {
      propName: safeName,
      template: resolvedTemplate,
      dsl: [
        `# Auto-generated Sculta-Pipe bisected valve cutaway: ${safeName}`,
        `body = pipe(0.55, 0.40, 1.4) | bisect(normal=(0, -1, 0), offset=0.0) | mat("valve_body", color=(0.24, 0.30, 0.38), metallic=0.75, roughness=0.35) | pivot("base") | group("${safeName}/body")`,
        `core_seal = cyl(0.38, 0.16, segs=32) | mat("seal_accent", color=(0.95, 0.28, 0.22), metallic=0.1, roughness=0.45) | group("${safeName}/core_seal")`
      ].join('\n')
    }
  }

  if (resolvedTemplate === 'cutaway_box' || cutaway) {
    return {
      propName: safeName,
      template: 'cutaway_box',
      dsl: [
        `# Auto-generated Sculta-Pipe cutaway prop: ${safeName}`,
        `_cut = box(1.2, 0.7, 1.2) | move(0.4, -0.3, 0.0)`,
        `shell_body = box(1.6, 1.0, 1.0) | bevel("all", 0.05) | shell(0.08) | cut(_cut) | mat("housing", color=(0.76, 0.80, 0.85), metallic=0.65, roughness=0.32) | pivot("base") | group("${safeName}/housing")`,
        `inner_core = cyl(0.24, 0.56, segs=24) | mat("core_copper", color=(0.90, 0.48, 0.22), metallic=0.88, roughness=0.24) | group("${safeName}/core")`
      ].join('\n')
    }
  }

  return {
    propName: safeName,
    template: 'hero_box',
    dsl: [
      `# Auto-generated Sculta-Pipe hero prop: ${safeName}`,
      `hero = box(1.2, 0.8, 0.8) | bevel("all", 0.06) | smooth(35) | pivot("base") | group("${safeName}/hero")`
    ].join('\n')
  }
}

/**
 * Builds CLI arguments for `sculta eval` (positional input path, no `--in` flag).
 */
export function buildScultaEvalArgs({
  dslPath,
  glbPath,
  previewPath,
  scene = true,
  strict = true,
  critique = true,
  profile = 'mechanical',
  view = 'quad',
  json = true
}) {
  const args = ['eval']
  if (strict) args.push('--strict')
  if (scene) args.push('--scene')
  if (critique) args.push('--critique', '--profile', profile)
  if (json) args.push('--json')
  args.push('--out', glbPath)
  if (previewPath) args.push('--render', previewPath, '--view', view)
  args.push(dslPath)
  return args
}

/**
 * Runs the external `sculta` CLI to emit a watertight `.glb` mesh + 4-view CPU PNG preview.
 * If `sculta` is not installed yet, writes the `.sculta` DSL file and returns install guidance.
 */
export async function buildScultaProp({
  propName,
  dsl,
  template = null,
  cutaway = true,
  outDir,
  scene = true,
  critique = true,
  profile = 'mechanical'
}) {
  fs.mkdirSync(outDir, { recursive: true })
  const safeName = String(propName || 'hero_prop').replace(/[^a-zA-Z0-9_-]/g, '_')
  const dslPath = path.join(outDir, `${safeName}.sculta`)
  const glbPath = path.join(outDir, `${safeName}.glb`)
  const previewPath = path.join(outDir, `${safeName}.preview.png`)
  const source = dsl || generateScultaPropDsl({ propName: safeName, cutaway, template }).dsl
  fs.writeFileSync(dslPath, source, 'utf8')

  const caps = probeShortsCapabilities()
  if (!caps.paths.sculta) {
    return {
      ok: false,
      status: 'sculta_not_installed',
      propName: safeName,
      dslPath,
      glbPath: null,
      previewPath: null,
      critique: null,
      hint: 'Install sculta CLI (cargo install sculta-cli or npx sculta-3d) to compile .sculta into watertight .glb + 4-view PNG.'
    }
  }

  const args = buildScultaEvalArgs({
    dslPath,
    glbPath,
    previewPath,
    scene,
    strict: true,
    critique,
    profile,
    json: true
  })

  const { stdout } = await new Promise((resolve, reject) => {
    const child = spawn(caps.paths.sculta, args, { cwd: outDir, stdio: ['ignore', 'pipe', 'pipe'] })
    let out = ''
    let stderr = ''
    child.stdout.on('data', (d) => { out += d.toString() })
    child.stderr.on('data', (d) => { stderr += d.toString() })
    child.on('error', reject)
    child.on('close', (code) => {
      if (code === 0) resolve({ stdout: out })
      else if (code === 3) reject(new Error(`sculta strict manifold/invariant check failed (3): ${stderr.slice(-300) || out.slice(-300)}`))
      else reject(new Error(`sculta failed (${code}): ${stderr.slice(-300) || out.slice(-300)}`))
    })
  })

  let report = null
  try {
    report = stdout.trim() ? JSON.parse(stdout) : null
  } catch {}

  return {
    ok: true,
    status: 'compiled',
    propName: safeName,
    dslPath,
    glbPath,
    previewPath: fs.existsSync(previewPath) ? previewPath : null,
    critique: report?.lint || report?.critique || null,
    parts: report?.parts || null
  }
}
