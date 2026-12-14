import { useEffect, useRef, useState } from 'react'
import { buildEpisode, randomBuild } from '../../../../core/video/buildEpisodes.js'

const api = '/api/shorts-generator/builds'
const pendingKey = 'samleng.completeBuilds.pending'

function remember(id) {
  try {
    if (id) localStorage.setItem(pendingKey, id)
    else localStorage.removeItem(pendingKey)
  } catch { /* The active job can still be recovered from the worker. */ }
}

async function request(url, options) {
  const response = await fetch(url, options)
  const data = await response.json()
  if (!response.ok || !data.success) throw new Error(data.error || 'The local worker did not respond.')
  return data.history ?? data.job
}

export function useCompleteBuild() {
  const [plan, setPlan] = useState(() => buildEpisode('pool'))
  const [job, setJob] = useState(null)
  const [history, setHistory] = useState([])
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  const [watch, setWatch] = useState(() => {
    try { return localStorage.getItem(pendingKey) || '' } catch { return '' }
  })
  const creating = useRef(false)

  useEffect(() => {
    let active = true
    let timer
    let failures = 0
    async function check() {
      try {
        const next = await request(watch ? api + '?id=' + encodeURIComponent(watch) : api)
        if (!active) return
        failures = 0
        if (next) {
          setPlan(buildEpisode(next.kind, next.variant, next.version))
          setJob(next)
          setError('')
          remember(next.state === 'running' ? next.id : '')
          if (next.state === 'running') {
            if (watch !== next.id) setWatch(next.id)
            else timer = setTimeout(check, 1800)
          }
          if (next.state === 'done') {
            setHistory(old => [next, ...old.filter(row => row.id !== next.id)].slice(0, 8))
          }
        }
      } catch (err) {
        if (!active) return
        if (err.message === 'Render not found.' || err.message === 'Invalid render ID.') {
          remember('')
        } else if (watch && failures++ < 4) {
          setError('Waiting for the local renderer to reconnect…')
          timer = setTimeout(check, 2000 * failures)
          return
        }
        setError(err.message)
        setJob(null)
      } finally {
        if (active) setBusy(false)
      }
    }
    check()
    return () => { active = false; clearTimeout(timer) }
  }, [watch])

  useEffect(() => {
    const controller = new AbortController()
    request(api + '?history=1', { signal: controller.signal })
      .then(rows => setHistory(existing => [...existing, ...rows.filter(row =>
        !existing.some(saved => saved.id === row.id))].slice(0, 8)))
      .catch(() => {}) // History is optional when offline.
    return () => controller.abort()
  }, [])

  function choose(next) {
    setError('')
    setPlan(next)
    setJob(null)
  }

  async function create() {
    if (creating.current || busy || job?.state === 'running') return
    creating.current = true
    setBusy(true)
    setError('')
    try {
      const next = await request(api, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ kind: plan.kind, variant: plan.variant, version: plan.version })
      })
      remember(next.id)
      setJob(next)
      setWatch(next.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
      creating.current = false
    }
  }

  return {
    plan, job, history, error, create, busy: busy || job?.state === 'running',
    select: kind => choose(buildEpisode(kind)),
    random: () => choose(randomBuild(plan)),
    open: row => {
      if (row.id === watch) {
        setPlan(buildEpisode(row.kind, row.variant, row.version))
        setJob(row)
      } else {
        setBusy(true)
        setWatch(row.id)
      }
    },
    download: name => api + '?id=' + job.id + '&file=' + name
  }
}
