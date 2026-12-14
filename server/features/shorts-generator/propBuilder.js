import { spawn } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { probeShortsCapabilities } from './referenceAnalyzer.js'

/**
 * Generates a declarative Sculta-Pipe DSL script for a Zack D. Films cutaway/hero prop.
 * Sculta (GPL-3.0) is invoked strictly as an external CLI subprocess (zero linking).
 */
export function generateScultaPropDsl({ propName = 'lock_box', cutaway = true }) {
  const safeName = String(propName || 'hero_prop').replace(/[^a-zA-Z0-9_-]/g, '_')
  if (cutaway) {
    return {
      propName: safeName,
      dsl: [
        `// Auto-generated Sculta-Pipe cutaway prop: ${safeName}`,
        `box(1.6, 1.0, 1.0)`,
        `| bevel(0.05)`,
        `| shell(0.08)`,
        `| cut(box(1.2, 0.7, 1.2) @ [0.4, -0.3, 0.0])`
      ].join('\n')
    }
  }
  return {
    propName: safeName,
    dsl: [
      `// Auto-generated Sculta-Pipe hero prop: ${safeName}`,
      `box(1.2, 0.8, 0.8) | bevel(0.06)`
    ].join('\n')
  }
}

/**
 * Runs the external `sculta` CLI to emit a watertight `.glb` mesh + 4-view CPU PNG preview.
 * If `sculta` is not installed yet, writes the `.sculta` DSL file and returns install guidance.
 */
export async function buildScultaProp({ propName, dsl, outDir }) {
  fs.mkdirSync(outDir, { recursive: true })
  const safeName = String(propName || 'hero_prop').replace(/[^a-zA-Z0-9_-]/g, '_')
  const dslPath = path.join(outDir, `${safeName}.sculta`)
  const glbPath = path.join(outDir, `${safeName}.glb`)
  const previewPath = path.join(outDir, `${safeName}.preview.png`)
  const source = dsl || generateScultaPropDsl({ propName: safeName, cutaway: true }).dsl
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
      hint: 'Install sculta CLI (cargo install sculta-cli or npx sculta-3d) to compile .sculta into watertight .glb + 4-view PNG.'
    }
  }

  await new Promise((resolve, reject) => {
    const child = spawn(caps.paths.sculta, [
      'eval', '--strict',
      '--in', dslPath,
      '--out', glbPath,
      '--render', previewPath
    ], { cwd: outDir, stdio: ['ignore', 'pipe', 'pipe'] })
    let stderr = ''
    child.stderr.on('data', (d) => { stderr += d.toString() })
    child.on('error', reject)
    child.on('close', (code) => {
      if (code === 0) resolve()
      else reject(new Error(`sculta failed (${code}): ${stderr.slice(-300)}`))
    })
  })

  return {
    ok: true,
    status: 'compiled',
    propName: safeName,
    dslPath,
    glbPath,
    previewPath: fs.existsSync(previewPath) ? previewPath : null
  }
}
