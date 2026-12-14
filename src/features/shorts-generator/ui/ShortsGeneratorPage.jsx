import CompleteBuild from './CompleteBuild.jsx'
import React from 'react'
import { useShortsGenerator } from '../model/useShortsGenerator.js'
import './shortsGenerator.css'

const LANGUAGE_OPTIONS = [
  { id: 'en', label: 'English (Global RPM)' },
  { id: 'km', label: 'Khmer (Samleng TTS)' }
]

const ENGINE_OPTIONS = [
  { id: 'hyperframes_25d', label: 'HyperFrames 2.5D Draft' },
  { id: 'blender_eevee', label: 'Blender EEVEE 3D Master' }
]

export function ShortsGeneratorPage() {
  const vm = useShortsGenerator()
  const isBusy = Boolean(vm.busyAction)

  return (
    <section className="sg-shell" aria-label="3D Shorts Generator">
      <CompleteBuild />
      <details>
        <summary>Advanced tools · Custom topics, references and render packages</summary>
      <div className="sg-header">
        <div>
          <h1 className="sg-title">3D Explainer Shorts Studio</h1>
          <p className="sg-subtitle">
            Prepare a custom script and export a package for manual rendering.
          </p>
        </div>
        {vm.capabilities && (
          <div className="sg-caps" aria-label="Local engine readiness">
            <span className={`sg-pill ${vm.capabilities.hyperframes ? 'sg-pill--ok' : 'sg-pill--warn'}`}>
              HyperFrames: {vm.capabilities.hyperframes ? 'Ready' : 'Missing'}
            </span>
            <span className={`sg-pill ${vm.capabilities.blender ? 'sg-pill--ok' : 'sg-pill--warn'}`}>
              Blender: {vm.capabilities.blender ? 'Ready' : 'Install Needed'}
            </span>
            <span className={`sg-pill ${vm.capabilities.sculta ? 'sg-pill--ok' : 'sg-pill--warn'}`}>
              Sculta CSG: {vm.capabilities.sculta ? 'Ready' : 'DSL Only'}
            </span>
          </div>
        )}
      </div>

      {vm.error && (
        <div className="sg-alert sg-alert--error" role="alert">
          {vm.error}
        </div>
      )}

      <div className="sg-grid">
        <div className="sg-card">
          <h2 className="sg-section-title">1. Topic and Style Controls</h2>
          <label className="sg-field">
            <span className="sg-label">Short Topic (Title Case, under 60 chars)</span>
            <input
              type="text"
              className="sg-input"
              value={vm.topic}
              onChange={(e) => vm.setTopic(e.target.value)}
              placeholder="How a Zipper Actually Works"
              disabled={isBusy}
            />
          </label>

          <label className="sg-field">
            <span className="sg-label">Reference Short URL (optional, rea-video / ffmpeg forensics)</span>
            <div className="sg-row">
              <input
                type="url"
                className="sg-input"
                value={vm.referenceUrl}
                onChange={(e) => vm.setReferenceUrl(e.target.value)}
                placeholder="https://www.youtube.com/shorts/BoHBOOExqds"
                disabled={isBusy}
              />
              <button
                type="button"
                className="sg-btn sg-btn--secondary"
                disabled={isBusy || !vm.referenceUrl.trim()}
                onClick={vm.analyzeReference}
              >
                {vm.busyAction === 'analyze' ? 'Analyzing...' : 'Analyze'}
              </button>
            </div>
          </label>

          <div className="sg-field">
            <span className="sg-label">Narration Language</span>
            <div className="sg-segment" role="radiogroup" aria-label="Narration Language">
              {LANGUAGE_OPTIONS.map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  role="radio"
                  aria-checked={vm.language === opt.id}
                  className={`sg-seg-btn ${vm.language === opt.id ? 'is-selected' : ''}`}
                  disabled={isBusy}
                  onClick={() => vm.setLanguage(opt.id)}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          <div className="sg-field">
            <span className="sg-label">Render Engine</span>
            <div className="sg-segment" role="radiogroup" aria-label="Render Engine">
              {ENGINE_OPTIONS.map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  role="radio"
                  aria-checked={vm.engine === opt.id}
                  className={`sg-seg-btn ${vm.engine === opt.id ? 'is-selected' : ''}`}
                  disabled={isBusy}
                  onClick={() => vm.setEngine(opt.id)}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          <div className="sg-actions">
            <button
              type="button"
              className="sg-btn sg-btn--primary"
              disabled={isBusy || !vm.topic.trim()}
              onClick={vm.generateScript}
            >
              {vm.busyAction === 'script' ? 'Directing Shots...' : 'Generate 5-Beat Blueprint'}
            </button>
            <button
              type="button"
              className="sg-btn sg-btn--secondary"
              disabled={isBusy || !vm.blueprint}
              onClick={vm.compileHeroProp}
            >
              {vm.busyAction === 'prop' ? 'Compiling Prop...' : 'Build Sculta Prop'}
            </button>
            <button
              type="button"
              className="sg-btn sg-btn--secondary"
              disabled={isBusy || !vm.blueprint}
              onClick={() => vm.buildAndRender(false)}
            >
              {vm.busyAction === 'render' ? 'Exporting...' : 'Export Render Package'}
            </button>
          </div>
        </div>

        <div className="sg-card">
          <div className="sg-row sg-row--between">
            <h2 className="sg-section-title">2. Shot-by-Shot Blueprint</h2>
            {vm.validation && (
              <span className={`sg-pill ${vm.validation.fidelityScore >= 85 ? 'sg-pill--ok' : 'sg-pill--warn'}`}>
                Style Fidelity: {vm.validation.fidelityScore}/100 ({vm.validation.metrics.shotCount} shots, {vm.validation.metrics.wps} WPS)
              </span>
            )}
          </div>

          {!vm.blueprint ? (
            <p className="sg-empty">
              Generate a 5-beat blueprint to inspect word-timed shots, camera alternation, and lighting shifts.
            </p>
          ) : (
            <div className="sg-table-wrap">
              <table className="sg-table">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Time</th>
                    <th>Beat</th>
                    <th>Camera</th>
                    <th>Narration</th>
                    <th>SFX</th>
                  </tr>
                </thead>
                <tbody>
                  {vm.blueprint.shots.map((s) => (
                    <tr key={s.index}>
                      <td>{s.index}</td>
                      <td>{s.startSec.toFixed(1)}s</td>
                      <td>{s.beat}</td>
                      <td>{s.shotType}</td>
                      <td lang={vm.language}>{s.narration}</td>
                      <td>{s.sfx}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {vm.renderResult?.package && (
            <div className="sg-alert sg-alert--ok" role="status">
              Exported {vm.renderResult.package.engine} package to {vm.renderResult.package.outDir}
            </div>
          )}
          {vm.propResult && (
            <div className="sg-alert sg-alert--ok" role="status">
              Prop {vm.propResult.propName}: {vm.propResult.status} ({vm.propResult.dslPath})
            </div>
          )}
        </div>
      </div>
      </details>
    </section>
  )
}
