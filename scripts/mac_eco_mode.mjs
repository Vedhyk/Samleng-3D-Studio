#!/usr/bin/env node
/**
 * Smart Eco & Focus Mode for Samleng Studio on macOS (Apple Silicon).
 * - status:  Inspect memory pressure, swap, and background resource hogs.
 * - safe:    Keep 9Router & Studio alive for online translation; stop WARP pool,
 *            idle SenseVoice, cliproxyapi, and SIGSTOP non-essential idle apps.
 * - deep:    Offline/Render mode; also stops 9Router & edge-tts-sidecar.
 * - restore: SIGCONT any frozen apps recorded in .samleng-runtime/eco-state.json.
 */
import fs from 'node:fs'
import path from 'node:path'
import { execSync } from 'node:child_process'
import { fileURLToPath, pathToFileURL } from 'node:url'
import {
  getWindowsSnapshotData,
  stopWindowsProcess,
  suspendWindowsProcess,
  resumeWindowsProcess,
  getWindowsProcessArgs
} from './eco_windows_adapter.mjs'

const IS_WIN = process.platform === 'win32'
const PROJECT_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const STATE_PATH = path.join(PROJECT_DIR, '.samleng-runtime', 'eco-state.json')

export function runCmd(cmd) {
  try {
    return execSync(cmd, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim()
  } catch {
    return ''
  }
}

export function parseVmStatAndSwap(memPressureOut, swapOut) {
  const freePages = Number((memPressureOut.match(/Pages free:\s+(\d+)/) || [])[1] || 0)
  const compressedPages = Number((memPressureOut.match(/Pages used by compressor:\s+(\d+)/) || [])[1] || 0)
  const freePct = Number((memPressureOut.match(/System-wide memory free percentage:\s+(\d+)%/) || [])[1] || 0)
  const swapUsedMb = Number((swapOut.match(/used\s*=\s*([\d.]+)M/) || [])[1] || 0)
  const swapTotalMb = Number((swapOut.match(/total\s*=\s*([\d.]+)M/) || [])[1] || 0)
  return {
    freePages,
    freeMb: Math.round((freePages * 16384) / (1024 * 1024)),
    compressedMb: Math.round((compressedPages * 16384) / (1024 * 1024)),
    freePct,
    swapUsedMb,
    swapTotalMb
  }
}

export function parsePsRows(psOutput) {
  const rows = []
  for (const line of String(psOutput || '').split('\n')) {
    const m = line.trim().match(/^(\d+)\s+(\d+)\s+([\d.]+)\s+(\d+)\s+(\S+)\s+(.*)$/)
    if (!m) continue
    rows.push({
      pid: Number(m[1]),
      ppid: Number(m[2]),
      cpu: Number(m[3]),
      rssKb: Number(m[4]),
      state: m[5],
      args: m[6]
    })
  }
  return rows
}

export function classifyProcesses(rows) {
  const result = {
    warpPool: [],
    cliproxy: [],
    nineRouter: [],
    sensevoice: [],
    edgeTts: [],
    heavyIdleApps: [],
    activeNetWorkers: false
  }
  const hasClipy = rows.some(r => /\/Clipy\.app\//i.test(r.args))
  const nineRouterPids = new Set(
    rows.filter(r => /9router\/cli\.js|9router/i.test(r.args)).map(r => r.pid)
  )

  for (const r of rows) {
    if (/emotional_tts\.py|yt-dlp|aria2c|vipDownloader/i.test(r.args)) {
      result.activeNetWorkers = true
    }
    if (/warp-pool.*(?:wireproxy|glider)|(?:wireproxy|glider).*warp-pool/i.test(r.args)) {
      result.warpPool.push(r)
    } else if (/cliproxyapi/i.test(r.args)) {
      result.cliproxy.push(r)
    } else if (nineRouterPids.has(r.pid) || (nineRouterPids.has(r.ppid) && /next-server|tray_darwin/i.test(r.args))) {
      result.nineRouter.push(r)
    } else if (/sensevoice_pipeline\.py.*--serve/i.test(r.args)) {
      result.sensevoice.push(r)
    } else if (/edge-tts-sidecar/i.test(r.args)) {
      result.edgeTts.push(r)
    } else if (/Microsoft Excel\.app|EXCEL\.EXE/i.test(r.args) || (hasClipy && /\/Flycut\.app\//i.test(r.args))) {
      result.heavyIdleApps.push(r)
    }
  }
  return result
}

export function buildEcoPlan(mode, classified, { isAuto = false } = {}) {
  const stopPids = []
  const freezePids = []
  const launchctlBootout = []

  if (mode === 'safe' || mode === 'deep') {
    if (!isAuto || !classified.activeNetWorkers) {
      for (const r of classified.warpPool) stopPids.push({ pid: r.pid, label: 'warp-pool', args: r.args, rssKb: r.rssKb })
    }
    if (!isAuto) {
      for (const r of classified.sensevoice) {
        if (r.cpu < 5.0) stopPids.push({ pid: r.pid, label: 'sensevoice-idle', args: r.args, rssKb: r.rssKb })
      }
    }
    for (const r of classified.heavyIdleApps) {
      if (!r.state.includes('T') && r.cpu < 2.0) {
        freezePids.push({ pid: r.pid, label: 'idle-app', args: r.args, rssKb: r.rssKb })
      }
    }
  }

  if (mode === 'deep' && !isAuto) {
    for (const r of classified.nineRouter) stopPids.push({ pid: r.pid, label: '9router', args: r.args, rssKb: r.rssKb })
    for (const r of classified.edgeTts) stopPids.push({ pid: r.pid, label: 'edge-tts', args: r.args, rssKb: r.rssKb })
  }

  return { stopPids, freezePids, launchctlBootout }
}

function getSystemSnapshot() {
  if (IS_WIN) {
    const { metrics, rows } = getWindowsSnapshotData()
    return { metrics, classified: classifyProcesses(rows) }
  }
  const memOut = runCmd('memory_pressure | tail -n 15')
  const swapOut = runCmd('sysctl vm.swapusage')
  const psOut = runCmd('ps -axo pid,ppid,%cpu,rss,state,args')
  const metrics = parseVmStatAndSwap(memOut, swapOut)
  const classified = classifyProcesses(parsePsRows(psOut))
  return { metrics, classified }
}

function sumRssMb(list) {
  return Math.round(list.reduce((acc, r) => acc + (r.rssKb || 0), 0) / 1024)
}

function readState() {
  try {
    return JSON.parse(fs.readFileSync(STATE_PATH, 'utf8'))
  } catch {
    return { frozen: [] }
  }
}

function writeState(state) {
  fs.mkdirSync(path.dirname(STATE_PATH), { recursive: true })
  fs.writeFileSync(STATE_PATH, JSON.stringify(state, null, 2))
}

function applyPlan(plan, dryRun = false) {
  const state = readState()
  const frozenRecords = Array.isArray(state.frozen) ? [...state.frozen] : []
  let stopped = 0
  let frozen = 0

  for (const item of plan.stopPids) {
    if (!dryRun) {
      if (IS_WIN) {
        if (stopWindowsProcess(item.pid)) stopped += 1
      } else {
        try { process.kill(item.pid, 'SIGTERM'); stopped += 1 } catch {}
      }
    } else {
      stopped += 1
    }
  }

  for (const item of plan.freezePids) {
    if (!dryRun) {
      const ok = IS_WIN ? suspendWindowsProcess(item.pid) : (() => { try { process.kill(item.pid, 'SIGSTOP'); return true } catch { return false } })()
      if (ok) {
        frozen += 1
        if (!frozenRecords.some(f => f.pid === item.pid)) {
          frozenRecords.push({ pid: item.pid, argsPrefix: item.args.slice(0, 80), at: new Date().toISOString() })
        }
      }
    } else {
      frozen += 1
    }
  }

  if (!dryRun) writeState({ frozen: frozenRecords })
  return { stopped, frozen }
}

function restoreFrozen(dryRun = false) {
  const state = readState()
  const remaining = []
  let resumed = 0
  for (const entry of state.frozen || []) {
    const currentArgs = IS_WIN ? getWindowsProcessArgs(entry.pid) : runCmd(`ps -p ${Number(entry.pid)} -o args=`)
    if (!currentArgs || !currentArgs.startsWith(entry.argsPrefix.slice(0, 30))) {
      continue
    }
    if (!dryRun) {
      const ok = IS_WIN ? resumeWindowsProcess(entry.pid) : (() => { try { process.kill(entry.pid, 'SIGCONT'); return true } catch { return false } })()
      if (ok) resumed += 1
      else remaining.push(entry)
    } else {
      resumed += 1
    }
  }
  if (!dryRun) writeState({ frozen: remaining })
  return { resumed }
}

function printSnapshot(title, { metrics, classified }) {
  console.log(`\n=== ${title} ===`)
  console.log(`Memory Free: ${metrics.freeMb} MB (${metrics.freePct}% system-wide) | Compressed: ${metrics.compressedMb} MB | Swap Used: ${metrics.swapUsedMb} / ${metrics.swapTotalMb} MB`)
  console.log(`- WARP pool (wireproxy/glider): ${classified.warpPool.length} procs (${sumRssMb(classified.warpPool)} MB)`)
  console.log(`- 9Router + next-server:        ${classified.nineRouter.length} procs (${sumRssMb(classified.nineRouter)} MB)`)
  console.log(`- SenseVoice --serve:           ${classified.sensevoice.length} procs (${sumRssMb(classified.sensevoice)} MB)`)
  console.log(`- Edge-TTS Go sidecar:          ${classified.edgeTts.length} procs (${sumRssMb(classified.edgeTts)} MB)`)
  console.log(`- cliproxyapi:                  ${classified.cliproxy.length} procs (${sumRssMb(classified.cliproxy)} MB)`)
  console.log(`- Heavy idle apps (Excel/dup):  ${classified.heavyIdleApps.length} procs (${sumRssMb(classified.heavyIdleApps)} MB)`)
}

async function main() {
  const args = process.argv.slice(2)
  const mode = args.find(a => !a.startsWith('-')) || 'status'
  const dryRun = args.includes('--dry-run')

  if (!['status', 'safe', 'deep', 'restore'].includes(mode)) {
    console.error('Usage: node scripts/mac_eco_mode.mjs [status|safe|deep|restore] [--dry-run]')
    process.exit(1)
  }

  const before = getSystemSnapshot()
  printSnapshot('Mac Resource Snapshot (Before)', before)

  if (mode === 'status') return

  if (mode === 'restore') {
    const { resumed } = restoreFrozen(dryRun)
    console.log(`\n[eco] ${dryRun ? '(dry-run) ' : ''}Resumed ${resumed} frozen app(s) via SIGCONT.`)
    return
  }

  const plan = buildEcoPlan(mode, before.classified)
  const { stopped, frozen } = applyPlan(plan, dryRun)
  console.log(`\n[eco] Mode="${mode}" ${dryRun ? '(dry-run) ' : ''}-> stopped ${stopped} background proc(s), froze ${frozen} idle app(s).`)

  if (!dryRun) {
    await new Promise(r => setTimeout(r, 400))
    const after = getSystemSnapshot()
    printSnapshot('Mac Resource Snapshot (After)', after)
  }
}

let _lastAutoEcoAt = 0

export function triggerAutoEco({
  mode = process.env.SAMLENG_AUTO_ECO_MODE === 'deep' ? 'deep' : 'safe',
  reason = 'auto',
  cooldownMs = 60_000,
  now = Date.now()
} = {}) {
  if (process.platform !== 'darwin' && process.platform !== 'win32') return { ran: false, skipped: 'unsupported-os' }
  if (process.env.NODE_TEST_CONTEXT) return { ran: false, skipped: 'test-context' }
  if (process.env.SAMLENG_AUTO_ECO === '0') return { ran: false, skipped: 'disabled' }
  if (now - _lastAutoEcoAt < cooldownMs) return { ran: false, skipped: 'cooldown' }
  try {
    _lastAutoEcoAt = now
    const { classified } = getSystemSnapshot()
    const plan = buildEcoPlan(mode, classified, { isAuto: true })
    const { stopped, frozen } = applyPlan(plan, false)
    return { ran: true, mode, reason, stopped, frozen }
  } catch (err) {
    return { ran: false, error: err?.message || String(err) }
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch(err => {
    console.error(err)
    process.exit(1)
  })
}
