import { useCallback, useEffect, useState } from 'react'

async function postJson(url, payload) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok || data.success === false) {
    throw new Error(data.error || `Request failed (${res.status})`)
  }
  return data
}

export function useShortsGenerator() {
  const [capabilities, setCapabilities] = useState(null)
  const [topic, setTopic] = useState('How a Zipper Actually Works')
  const [referenceUrl, setReferenceUrl] = useState('')
  const [language, setLanguage] = useState('en')
  const [engine, setEngine] = useState('hyperframes_25d')
  const [brandTag, setBrandTag] = useState('SAMLENG 3D')
  const [analysis, setAnalysis] = useState(null)
  const [blueprint, setBlueprint] = useState(null)
  const [validation, setValidation] = useState(null)
  const [propResult, setPropResult] = useState(null)
  const [renderResult, setRenderResult] = useState(null)
  const [criticReport, setCriticReport] = useState(null)
  const [busyAction, setBusyAction] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    fetch('/api/shorts-generator/capabilities')
      .then((r) => r.json())
      .then((d) => {
        if (active && d?.capabilities) {
          setCapabilities(d.capabilities)
          if (d.capabilities.recommendedEngine) setEngine(d.capabilities.recommendedEngine)
        }
      })
      .catch(() => {})
    return () => { active = false }
  }, [])

  const runAction = useCallback(async (actionName, fn) => {
    setBusyAction(actionName)
    setError('')
    try {
      return await fn()
    } catch (err) {
      setError(err.message || 'Action failed.')
      return null
    } finally {
      setBusyAction(null)
    }
  }, [])

  const analyzeReference = useCallback(() => runAction('analyze', async () => {
    const data = await postJson('/api/shorts-generator/analyze', { url: referenceUrl })
    setAnalysis(data.analysis)
    return data.analysis
  }), [referenceUrl, runAction])

  const generateScript = useCallback(() => runAction('script', async () => {
    const data = await postJson('/api/shorts-generator/script', {
      topic,
      language,
      brandTag,
      referenceSummary: analysis
    })
    setBlueprint(data.blueprint)
    setValidation(data.validation)
    setRenderResult(null)
    return data.blueprint
  }), [topic, language, brandTag, analysis, runAction])

  const compileHeroProp = useCallback(() => runAction('prop', async () => {
    const heroProp = blueprint?.actors?.[1]?.heroProp || 'lock_box'
    const data = await postJson('/api/shorts-generator/props', { propName: heroProp, cutaway: true })
    setPropResult(data.prop)
    return data.prop
  }), [blueprint, runAction])

  const buildAndRender = useCallback((executeRender = false) => runAction('render', async () => {
    const data = await postJson('/api/shorts-generator/render', {
      blueprint,
      engine,
      executeRender
    })
    setRenderResult(data)
    return data
  }), [blueprint, engine, runAction])

  const runCritic = useCallback((slug) => runAction('critic', async () => {
    const targetSlug = String(slug || blueprint?.id || '').trim()
    const data = await postJson('/api/shorts-generator/critic', { slug: targetSlug, requireReview: false })
    setCriticReport(data.report)
    return data.report
  }), [blueprint, runAction])

  return {
    capabilities,
    topic, setTopic,
    referenceUrl, setReferenceUrl,
    language, setLanguage,
    engine, setEngine,
    brandTag, setBrandTag,
    analysis,
    blueprint,
    validation,
    propResult,
    renderResult,
    criticReport,
    busyAction,
    error,
    analyzeReference,
    generateScript,
    compileHeroProp,
    buildAndRender,
    runCritic
  }
}
