'use client'

import { useId, useRef } from 'react'

export function SectionTabs({ label, items, selected, onSelect, children }) {
  const id = useId()
  const labels = useRef([])
  const active = items.findIndex((item) => item.key === selected)
  function keyDown(event, index) {
    const rtl = window.getComputedStyle(event.currentTarget).direction === 'rtl'
    let target
    if (event.key === 'Home') target = 0
    else if (event.key === 'End') target = items.length - 1
    else if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      const advance = (event.key === 'ArrowRight') !== rtl ? 1 : -1
      target = (index + advance + items.length) % items.length
    } else return
    event.preventDefault()
    labels.current[target]?.focus()
    onSelect(items[target].key)
  }
  return (
    <>
      <div className="tabs section-tabs" role="tablist" aria-label={label}>
        {items.map(({ key, title }, index) => (
          <button
            type="button"
            role="tab"
            id={id + '-tab-' + index}
            aria-selected={key === selected}
            aria-controls={id + '-panel'}
            tabIndex={key === selected ? 0 : -1}
            key={key}
            className={key === selected ? 'selected' : ''}
            onClick={() => onSelect(key)}
            ref={(element) => {
              labels.current[index] = element
            }}
            onKeyDown={(event) => keyDown(event, index)}
          >
            {title}
          </button>
        ))}
      </div>
      <div role="tabpanel" id={id + '-panel'} aria-labelledby={id + '-tab-' + active} tabIndex={0}>
        {children}
      </div>
    </>
  )
}
