import React from 'react'
import CompleteBuild from './CompleteBuild.jsx'
import AdvancedTools from './AdvancedTools.jsx'
import CommandPalette from './CommandPalette.jsx'
import Icon from './Icon.jsx'
import { useShortsGenerator } from '../model/useShortsGenerator.js'
import './shortsGenerator.css'

function Readiness({ capabilities }) {
  if (!capabilities) return null
  const items = [
    ['Blender', capabilities.blender, 'ready', 'not installed'],
    ['HyperFrames', capabilities.hyperframes, 'ready', 'missing'],
    ['Sculta', capabilities.sculta, 'ready', 'script only']
  ]
  return (
    <ul className="readiness" aria-label="Local engine readiness">
      {items.map(([name, ok, yes, no]) => (
        <li key={name} data-ok={ok || undefined}>
          <Icon name={ok ? 'check' : 'alert'} /> {name} {ok ? yes : no}
        </li>
      ))}
    </ul>
  )
}

export function ShortsGeneratorPage() {
  const vm = useShortsGenerator()
  return (
    <div className="app">
      <header className="app-bar">
        <span className="app-name">Samleng 3D Studio</span>
        <Readiness capabilities={vm.capabilities} />
        <CommandPalette vm={vm} />
      </header>
      <main aria-label="3D shorts">
        <CompleteBuild />
        <AdvancedTools vm={vm} />
      </main>
    </div>
  )
}
