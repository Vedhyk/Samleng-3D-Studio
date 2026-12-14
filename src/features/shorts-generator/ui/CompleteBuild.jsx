import React from 'react'
import { useCompleteBuild } from '../model/useCompleteBuild.js'
import { buildEpisode } from '../../../../core/video/buildEpisodes.js'
import pool from './pool.jpg'
import cabin from './cabin.jpg'
import './completeBuild.css'

const designs = { pool: 'Glass pool', cabin: 'A-frame cabin' }

export default function CompleteBuild() {
  const vm = useCompleteBuild()
  const { job, plan, busy } = vm
  const ready = job?.state === 'done'
  const poster = plan.kind === 'pool' ? pool : cabin
  const words = plan.beats.flatMap(row => row.cards).join(' ').split(/\s+/).length
  return (
    <div className="sg-build" onKeyDown={event => { if (event.key !== 'Escape') event.stopPropagation() }}>
      <div className="sg-row sg-row--between">
        <h1>3D Shorts</h1>
        <div className="sg-row sg-options">
          {Object.entries(designs).map(([id, label]) => (
            <button key={id} type="button" className="sg-btn sg-btn--secondary"
              aria-pressed={plan.kind === id} disabled={busy} onClick={() => vm.select(id)}>{label}</button>
          ))}
          <button type="button" className="sg-btn sg-btn--secondary" disabled={busy} onClick={vm.random}>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h4l10 14h4m-4-4 4 4-4 4M3 19h4l3-4M14 9l3-4h4m-4-4 4 4-4 4" /></svg>
            Random
          </button>
        </div>
      </div>
      <div className="sg-editor">
        <div className="sg-picture">
          {ready ? <video controls playsInline loop key={job.id} poster={poster} src={vm.download('video.mp4')} />
            : <img src={poster} alt={'Finished ' + designs[plan.kind] + ' preview'} />}
        </div>
        <div className="sg-script">
          <div>
            <div className="sg-kicker">40 seconds · 1080 × 1920 · 30 fps</div>
            <h2 aria-live="polite">{plan.title}</h2>
            <p>{words} words · Daniel · English · Music and sound effects · Captions</p>
          </div>
          <ol tabIndex={0} aria-label="Build sequence and narration">
            {plan.beats.map(row => (
              <li key={row.stage}>
                <time>{row.start.toFixed(1)}s</time>
                <b>{row.stage}</b>
                <span>{row.cards.join(' ')}</span>
              </li>
            ))}
          </ol>
          <div aria-live="polite">
            {vm.error && <div role="alert" className="sg-alert sg-alert--error">{vm.error}</div>}
            {job?.state === 'running' && <>
              <div>{job.stage} · {job.percent}%</div>
              <progress max="100" value={job.percent} aria-label="Video creation" />
            </>}
            {job?.state === 'failed' && <div role="alert" className="sg-alert sg-alert--error">{job.stage}</div>}
            {ready && <div className="sg-results">
              <b>Ready · {job.report.frames} frames · {job.report.lufs} LUFS</b>
              <a href={vm.download('video.mp4')} download={plan.title + '.mp4'}>Download MP4</a>
              <a href={vm.download('captions.srt')} download={plan.title + '.srt'}>Subtitles</a>
              <a href={vm.download('report.json')} download={plan.title + '.json'}>Quality report</a>
            </div>}
          </div>
          <div className="sg-row sg-row--between">
            <p>Random picks a build and script variation.<br />The first render takes longer. Saved scenes are reused.</p>
            <button disabled={busy} type="button" className="sg-btn sg-btn--primary" onClick={vm.create}>
              {job?.state === 'running' ? 'Creating video…' : 'Create With All'}
            </button>
          </div>
        </div>
      </div>
      {vm.history.length > 0 && <div className="sg-actions">
        <b>Recent videos</b>
        {vm.history.map(row => <button type="button" disabled={busy} key={row.id} onClick={() => vm.open(row)}
          className="sg-btn sg-btn--secondary">{buildEpisode(row.kind, row.variant).title}</button>)}
      </div>}
    </div>
  )
}
