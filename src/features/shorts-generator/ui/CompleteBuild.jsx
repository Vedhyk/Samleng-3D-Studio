import React, { useState } from 'react'
import { useCompleteBuild } from '../model/useCompleteBuild.js'
import { buildEpisode } from '../../../../core/video/buildEpisodes.js'
import Icon from './Icon.jsx'
import pool from './pool.jpg'
import cabin from './cabin.jpg'
import './completeBuild.css'

const designs = [
  { id: 'pool', label: 'Glass pool', image: pool },
  { id: 'cabin', label: 'A-frame cabin', image: cabin }
]

export default function CompleteBuild() {
  const vm = useCompleteBuild()
  const { job, plan, busy } = vm
  const [focusRow, setFocusRow] = useState(null)
  const ready = job?.state === 'done'
  const running = job?.state === 'running'
  const poster = (designs.find(d => d.id === plan.kind) || designs[0]).image
  const label = (designs.find(d => d.id === plan.kind) || designs[0]).label
  const words = plan.beats.flatMap(row => row.cards).join(' ').split(/\s+/).length
  const total = 40

  return (
    <div className="build">
      <div className="build-stage">
        <div className="device">
          {ready
            ? <video controls playsInline loop key={job.id} poster={poster} src={vm.download('video.mp4')} />
            : <img src={poster} alt={`Preview frame of the ${label} build`} />}
        </div>
        <div className="choice" role="radiogroup" aria-label="Build design">
          {designs.map(d => (
            <button key={d.id} type="button" role="radio" aria-checked={plan.kind === d.id}
              disabled={busy} onClick={() => vm.select(d.id)}>{d.label}</button>
          ))}
          <button type="button" className="choice-random" disabled={busy} onClick={vm.random}>
            <Icon name="shuffle" /> Surprise me
          </button>
        </div>
      </div>

      <div className="build-script">
        <header className="build-head">
          <h1 aria-live="polite">{plan.title}</h1>
          <p className="build-facts">
            <span>40 seconds</span><span>1080 × 1920 at 30 fps</span><span>{words} words</span>
            <span>Daniel voice</span><span>Music, effects, captions</span>
          </p>
        </header>

        <div className="strip" aria-hidden="true">
          {plan.beats.map((row, i) => (
            <span key={row.stage} data-active={focusRow === i || undefined}
              style={{ flexGrow: beatLength(plan.beats, i, total) }} title={row.stage} />
          ))}
        </div>

        <ol className="beats" tabIndex={0} aria-label="Build sequence and narration">
          {plan.beats.map((row, i) => (
            <li key={row.stage} data-active={focusRow === i || undefined}
              onPointerEnter={() => setFocusRow(i)} onPointerLeave={() => setFocusRow(null)}>
              <time>{row.start.toFixed(1)}s</time>
              <b>{row.stage}</b>
              <span>{row.cards.join(' ')}</span>
            </li>
          ))}
        </ol>

        {vm.history.length > 0 && (
          <div className="history">
            <h2>Recent builds</h2>
            <div>
              {vm.history.map(row => (
                <button type="button" disabled={busy} key={row.id} onClick={() => vm.open(row)}>
                  <Icon name="film" /> {buildEpisode(row.kind, row.variant).title}
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="actionbar">
          <div className="actionbar-status" aria-live="polite">
            {vm.error && <p role="alert" className="status status--error"><Icon name="alert" /> {vm.error}</p>}
            {job?.state === 'failed' && <p role="alert" className="status status--error"><Icon name="alert" /> {job.stage}</p>}
            {running && (
              <label className="progress">
                <span>{job.stage}, {job.percent}%</span>
                <progress max="100" value={job.percent} />
              </label>
            )}
            {ready && (
              <div className="results">
                <p className="status status--ok"><Icon name="check" /> Ready: {job.report.frames} frames at {job.report.lufs} LUFS</p>
                <a href={vm.download('video.mp4')} download={`${plan.title}.mp4`}><Icon name="download" /> Video</a>
                <a href={vm.download('captions.srt')} download={`${plan.title}.srt`}><Icon name="download" /> Subtitles</a>
                <a href={vm.download('report.json')} download={`${plan.title}.json`}><Icon name="download" /> Quality report</a>
              </div>
            )}
            {!running && !ready && !vm.error && job?.state !== 'failed' && (
              <p className="hint">The first render takes longer. Saved scenes are reused.</p>
            )}
          </div>
          <button type="button" className="primary" disabled={busy} onClick={vm.create}>
            <Icon name="play" /> {running ? 'Creating video…' : 'Create video'}
          </button>
        </div>
      </div>
    </div>
  )
}

function beatLength(beats, i, total) {
  const end = i + 1 < beats.length ? beats[i + 1].start : total
  return Math.max(end - beats[i].start, 0.1)
}
