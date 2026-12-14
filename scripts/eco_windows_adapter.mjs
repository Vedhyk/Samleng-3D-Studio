/**
 * Windows (win32) process & memory adapter for Smart Eco Mode.
 * Uses PowerShell CIM queries and ntdll NtSuspendProcess/NtResumeProcess
 * so no external binaries (like Sysinternals pssuspend) are required.
 */
import { execSync } from 'node:child_process'

function runPs(script) {
  try {
    const encoded = Buffer.from(script, 'utf16le').toString('base64')
    return execSync(`powershell -NoProfile -NonInteractive -EncodedCommand ${encoded}`, {
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore']
    }).trim()
  } catch {
    return ''
  }
}

export function parseWindowsMemoryJson(jsonStr) {
  try {
    const data = JSON.parse(jsonStr || '{}')
    const totalKb = Number(data.TotalVisibleMemorySize || 0)
    const freeKb = Number(data.FreePhysicalMemory || 0)
    const totalMb = Math.round(totalKb / 1024)
    const freeMb = Math.round(freeKb / 1024)
    const freePct = totalKb > 0 ? Math.round((freeKb / totalKb) * 100) : 0
    return {
      freePages: 0,
      freeMb,
      compressedMb: 0,
      freePct,
      swapUsedMb: Math.max(0, totalMb - freeMb),
      swapTotalMb: totalMb
    }
  } catch {
    return { freePages: 0, freeMb: 0, compressedMb: 0, freePct: 0, swapUsedMb: 0, swapTotalMb: 0 }
  }
}

export function parseWindowsProcessJson(jsonStr) {
  try {
    const raw = JSON.parse(jsonStr || '[]')
    const list = Array.isArray(raw) ? raw : (raw && typeof raw === 'object' ? [raw] : [])
    return list
      .filter(p => p && Number.isFinite(Number(p.ProcessId)))
      .map(p => ({
        pid: Number(p.ProcessId),
        ppid: Number(p.ParentProcessId || 0),
        cpu: 0,
        rssKb: Math.round(Number(p.WorkingSetSize || 0) / 1024),
        state: 'R',
        args: String(p.CommandLine || p.Name || '')
      }))
  } catch {
    return []
  }
}

export function getWindowsSnapshotData() {
  const memJson = runPs(
    'Get-CimInstance Win32_OperatingSystem | Select-Object TotalVisibleMemorySize,FreePhysicalMemory | ConvertTo-Json -Compress'
  )
  const procJson = runPs(
    'Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,WorkingSetSize,Name,CommandLine | ConvertTo-Json -Compress'
  )
  return {
    metrics: parseWindowsMemoryJson(memJson),
    rows: parseWindowsProcessJson(procJson)
  }
}

export function stopWindowsProcess(pid) {
  try {
    execSync(`taskkill /PID ${Number(pid)} /T /F`, { stdio: 'ignore' })
    return true
  } catch {
    try {
      process.kill(Number(pid), 'SIGTERM')
      return true
    } catch {
      return false
    }
  }
}

function invokeNtSuspend(pid, resume = false) {
  const fn = resume ? 'NtResumeProcess' : 'NtSuspendProcess'
  const ps = [
    '$sig = @\'',
    '[DllImport("ntdll.dll")] public static extern int NtSuspendProcess(IntPtr h);',
    '[DllImport("ntdll.dll")] public static extern int NtResumeProcess(IntPtr h);',
    '\'@',
    '$nt = Add-Type -MemberDefinition $sig -Name "NtProc" -Namespace "Win32" -PassThru',
    `$p = Get-Process -Id ${Number(pid)} -ErrorAction Stop`,
    `$nt::${fn}($p.Handle) | Out-Null`
  ].join('\n')
  try {
    const encoded = Buffer.from(ps, 'utf16le').toString('base64')
    execSync(`powershell -NoProfile -NonInteractive -EncodedCommand ${encoded}`, { stdio: 'ignore' })
    return true
  } catch {
    return false
  }
}

export const suspendWindowsProcess = (pid) => invokeNtSuspend(pid, false)
export const resumeWindowsProcess = (pid) => invokeNtSuspend(pid, true)

export function getWindowsProcessArgs(pid) {
  return runPs(`(Get-CimInstance Win32_Process -Filter "ProcessId=${Number(pid)}").CommandLine`)
}
