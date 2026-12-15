import React, { useEffect, useMemo, useRef, useState } from 'react'

/**
 * Keyboard-first Command Palette (adapted from GDevelop's CommandManager).
 * Opens on Cmd+K / Ctrl+K or via the header trigger button.
 */
export default function CommandPalette({ vm }) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [activeIndex, setActiveIndex] = useState(0)
  const inputRef = useRef(null)

  const commands = useMemo(() => [
    {
      id: 'generate-script',
      label: 'Generate 3D shorts script',
      group: 'Pipeline',
      disabled: !vm.topic.trim() || Boolean(vm.busyAction),
      run: () => vm.generateScript()
    },
    {
      id: 'compile-prop',
      label: 'Compile hero Sculta prop',
      group: 'Geometry',
      disabled: Boolean(vm.busyAction),
      run: () => vm.compileHeroProp()
    },
    {
      id: 'build-package',
      label: `Build ${vm.engine === 'blender_eevee' ? 'Blender EEVEE' : 'HyperFrames 2.5D'} package`,
      group: 'Render',
      disabled: !vm.blueprint || Boolean(vm.busyAction),
      run: () => vm.buildAndRender(false)
    },
    {
      id: 'run-critic',
      label: 'Run visual & spatial critic audit',
      group: 'QA',
      disabled: !vm.blueprint?.id || Boolean(vm.busyAction),
      run: () => vm.runCritic(vm.blueprint?.id)
    },
    {
      id: 'toggle-language',
      label: `Switch language to ${vm.language === 'en' ? 'Khmer (km)' : 'English (en)'}`,
      group: 'Settings',
      disabled: false,
      run: () => vm.setLanguage(vm.language === 'en' ? 'km' : 'en')
    },
    {
      id: 'toggle-engine',
      label: `Switch engine to ${vm.engine === 'hyperframes_25d' ? 'Blender EEVEE' : 'HyperFrames 2.5D'}`,
      group: 'Settings',
      disabled: false,
      run: () => vm.setEngine(vm.engine === 'hyperframes_25d' ? 'blender_eevee' : 'hyperframes_25d')
    }
  ], [vm])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return commands
    return commands.filter((c) => c.label.toLowerCase().includes(q) || c.group.toLowerCase().includes(q))
  }, [commands, query])

  useEffect(() => {
    const onKeyDown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setOpen((prev) => !prev)
      } else if (e.key === 'Escape' && open) {
        setOpen(false)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [open])

  useEffect(() => {
    if (open) {
      setQuery('')
      setActiveIndex(0)
      requestAnimationFrame(() => inputRef.current?.focus())
    }
  }, [open])

  const execute = (cmd) => {
    if (!cmd || cmd.disabled) return
    setOpen(false)
    cmd.run()
  }

  const handleInputKeyDown = (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setActiveIndex((i) => (filtered.length ? (i + 1) % filtered.length : 0))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setActiveIndex((i) => (filtered.length ? (i - 1 + filtered.length) % filtered.length : 0))
    } else if (e.key === 'Enter' && filtered[activeIndex]) {
      e.preventDefault()
      execute(filtered[activeIndex])
    }
  }

  return (
    <>
      <button
        type="button"
        className="secondary cmd-trigger"
        onClick={() => setOpen(true)}
        aria-haspopup="dialog"
        aria-expanded={open}
      >
        Commands (Cmd+K)
      </button>
      {open && (
        <div className="cmd-backdrop" role="presentation" onClick={() => setOpen(false)}>
          <div
            className="cmd-dialog"
            role="dialog"
            aria-modal="true"
            aria-label="Studio command palette"
            onClick={(e) => e.stopPropagation()}
          >
            <input
              ref={inputRef}
              type="text"
              className="cmd-input"
              value={query}
              onChange={(e) => { setQuery(e.target.value); setActiveIndex(0) }}
              onKeyDown={handleInputKeyDown}
              placeholder="Type a studio command..."
              aria-label="Filter commands"
            />
            <ul className="cmd-list" role="listbox" aria-label="Available commands">
              {filtered.length === 0 ? (
                <li className="cmd-empty">No matching commands.</li>
              ) : filtered.map((cmd, idx) => (
                <li key={cmd.id} role="option" aria-selected={idx === activeIndex}>
                  <button
                    type="button"
                    className="cmd-item"
                    data-active={idx === activeIndex || undefined}
                    disabled={cmd.disabled}
                    onClick={() => execute(cmd)}
                  >
                    <span>{cmd.label}</span>
                    <span className="cmd-group">{cmd.group}</span>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </>
  )
}
