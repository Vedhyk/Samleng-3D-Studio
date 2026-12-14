/**
 * Native acceleration switch (kill switch) for the Rust/Tauri ports.
 *
 * The Rust ports are a fast path, never the only path: the JavaScript
 * implementation stays the reference. This module makes that explicit so a bad
 * native build can be bisected in the field without shipping a release.
 *
 * Disable order (first match wins):
 *   1. setNativeAccelerationEnabled(false)  — runtime/tests
 *   2. globalThis.__SAMLENG_NATIVE__ === false
 *   3. SAMLENG_NATIVE=0|false|off|no         — Node, Electron main, scripts
 *   4. SAMLENG_DISABLE_NATIVE=1|true|yes|on  — explicit kill switch
 *
 * A port is only used when the switch is on *and* the desktop bridge exposes
 * the command; otherwise callers fall back to JavaScript and report
 * engine: 'js', so a take receipt can record which engine actually ran.
 */

const FALSEY = new Set(['0', 'false', 'off', 'no', 'disabled'])
const TRUTHY = new Set(['1', 'true', 'on', 'yes', 'enabled'])

let runtimeOverride = null

function readEnv() {
  if (typeof process === 'undefined' || !process.env) return {}
  return process.env
}

export function isNativeAccelerationEnabled() {
  if (runtimeOverride !== null) return runtimeOverride

  if (globalThis.__SAMLENG_NATIVE__ === false) return false

  const env = readEnv()
  const nativeFlag = String(env.SAMLENG_NATIVE ?? '').trim().toLowerCase()
  if (nativeFlag && FALSEY.has(nativeFlag)) return false

  const disableFlag = String(env.SAMLENG_DISABLE_NATIVE ?? '').trim().toLowerCase()
  if (disableFlag && TRUTHY.has(disableFlag)) return false

  return true
}

/** Force the fast path on/off. Pass null to go back to env/global defaults. */
export function setNativeAccelerationEnabled(enabled) {
  runtimeOverride = enabled === null || enabled === undefined ? null : Boolean(enabled)
  return isNativeAccelerationEnabled()
}

/** Drop the runtime override (used by tests between cases). */
export function resetNativeAccelerationOverride() {
  runtimeOverride = null
}
