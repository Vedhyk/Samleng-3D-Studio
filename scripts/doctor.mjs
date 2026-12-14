import fs from 'node:fs'
import path from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const has = p => fs.existsSync(path.join(root, p))
const cmd = (c, a) => { const r = spawnSync(c, a, { encoding: 'utf8' }); return r.status === 0 ? (r.stdout || '').split('\n')[0] : null }
const checks = [
  ['blender', cmd('blender', ['--version'])],
  ['ffmpeg', cmd('ffmpeg', ['-version'])],
  ['python venv (.venv)', has('.venv/bin/python')],
  ['edge_tts in venv', has('.venv/bin/python') && spawnSync(path.join(root, '.venv/bin/python'), ['-c', 'import edge_tts']).status === 0],
  ['edge-tts Go sidecar', has('server/go-edge-tts/edge-tts-sidecar')],
  ['9router-go binary', has('bin/9router-go')],
  ['9router data (runtime/9router/db)', has('runtime/9router/db/data.sqlite')],
  ['.env.local', has('.env.local')],
  ['PBR textures (tmp/pbr_assets)', has('tmp/pbr_assets')],
  ['SFX bank', has('promo-video/assets-library/sfx')],
  ['lowpoly character library', has('assets/lowpoly-library')]
]
let bad = 0
for (const [name, ok] of checks) { console.log(`${ok ? 'OK  ' : 'MISS'} ${name}${typeof ok === 'string' ? ` (${ok})` : ''}`); if (!ok) bad++ }
process.exit(bad ? 1 : 0)
