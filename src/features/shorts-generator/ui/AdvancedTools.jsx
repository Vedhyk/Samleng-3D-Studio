import React from 'react'
import Icon from './Icon.jsx'

const LANGUAGES = [
  { id: 'en', label: 'English' },
  { id: 'km', label: 'Khmer' }
]
const ENGINES = [
  { id: 'hyperframes_25d', label: 'HyperFrames draft' },
  { id: 'blender_eevee', label: 'Blender master' }
]

function Segmented({ label, options, value, onChange, disabled }) {
  return (
    <div className="field">
      <span className="field-label" id={`seg-${label}`}>{label}</span>
      <div className="seg" role="radiogroup" aria-labelledby={`seg-${label}`}>
        {options.map(o => (
          <button key={o.id} type="button" role="radio" aria-checked={value === o.id}
            disabled={disabled} onClick={() => onChange(o.id)}>{o.label}</button>
        ))}
      </div>
    </div>
  )
}

export default function AdvancedTools({ vm }) {
  const busy = Boolean(vm.busyAction)
  return (
    <details className="advanced">
      <summary><Icon name="chevron" /> Custom topic and render package</summary>
      <div className="advanced-body">
        {vm.error && <p className="status status--error" role="alert"><Icon name="alert" /> {vm.error}</p>}

        <form className="panel" onSubmit={e => { e.preventDefault(); vm.generateScript() }}>
          <h2>Write your own</h2>
          <label className="field">
            <span className="field-label">Topic</span>
            <input type="text" value={vm.topic} disabled={busy} maxLength={60}
              onChange={e => vm.setTopic(e.target.value)} placeholder="How a zipper works" />
            <span className="field-help">Title case, under 60 characters.</span>
          </label>
          <div className="field">
            <label className="field-label" htmlFor="ref-url">Reference short (optional)</label>
            <div className="field-row">
              <input id="ref-url" type="url" value={vm.referenceUrl} disabled={busy}
                onChange={e => vm.setReferenceUrl(e.target.value)} placeholder="Paste a Shorts link" />
              <button type="button" className="secondary" disabled={busy || !vm.referenceUrl.trim()} onClick={vm.analyzeReference}>
                {vm.busyAction === 'analyze' ? 'Analyzing…' : 'Analyze'}
              </button>
            </div>
          </div>
          <Segmented label="Narration language" options={LANGUAGES} value={vm.language} onChange={vm.setLanguage} disabled={busy} />
          <Segmented label="Render engine" options={ENGINES} value={vm.engine} onChange={vm.setEngine} disabled={busy} />
          <div className="panel-actions">
            <button type="submit" className="secondary" disabled={busy || !vm.topic.trim()}>
              {vm.busyAction === 'script' ? 'Writing shots…' : 'Write shot list'}
            </button>
            <button type="button" className="secondary" disabled={busy || !vm.blueprint} onClick={vm.compileHeroProp}>
              {vm.busyAction === 'prop' ? 'Building prop…' : 'Build hero prop'}
            </button>
            <button type="button" className="secondary" disabled={busy || !vm.blueprint} onClick={() => vm.buildAndRender(false)}>
              {vm.busyAction === 'render' ? 'Exporting…' : 'Export render package'}
            </button>
          </div>
        </form>

        <section className="panel" aria-labelledby="shots-title">
          <div className="panel-head">
            <h2 id="shots-title">Shot list</h2>
            {vm.validation && (
              <p className="status" data-ok={vm.validation.fidelityScore >= 85 || undefined}>
                <Icon name={vm.validation.fidelityScore >= 85 ? 'check' : 'alert'} />
                Style match {vm.validation.fidelityScore} of 100, {vm.validation.metrics.shotCount} shots
              </p>
            )}
          </div>
          {!vm.blueprint ? (
            <p className="empty">No shots yet. Write a topic and choose Write shot list to see timed shots, camera moves and lighting.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead><tr><th scope="col">Shot</th><th scope="col">Start</th><th scope="col">Beat</th><th scope="col">Camera</th><th scope="col">Narration</th><th scope="col">Sound</th></tr></thead>
                <tbody>
                  {vm.blueprint.shots.map(s => (
                    <tr key={s.index}>
                      <td>{s.index}</td><td>{s.startSec.toFixed(1)}s</td><td>{s.beat}</td><td>{s.shotType}</td>
                      <td lang={vm.language}>{s.narration}</td><td>{s.sfx}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {vm.renderResult?.package && <p className="status status--ok" role="status"><Icon name="check" /> Exported {vm.renderResult.package.engine} package to {vm.renderResult.package.outDir}</p>}
          {vm.propResult && <p className="status status--ok" role="status"><Icon name="check" /> {vm.propResult.propName}: {vm.propResult.status} ({vm.propResult.dslPath})</p>}
        </section>
      </div>
    </details>
  )
}
