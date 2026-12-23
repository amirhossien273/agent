'use client'

import { useEffect, useRef, useState } from 'react'
import { useTranslations } from 'next-intl'
import { ArrowLeft, ArrowRight, Check } from 'lucide-react'
import { Button } from '@/components/ui/Button'

export function WizardProgress({ steps, index }) {
  const t = useTranslations('product')
  return (
    <ol className="wizard-progress" aria-label={t('wizardProgress')}>
      {steps.map((step, position) => (
        <li
          key={step.title}
          aria-current={position === index ? 'step' : undefined}
          data-done={position < index}
        >
          <span className="step-index" aria-hidden>
            {position < index ? <Check size={14} /> : position + 1}
          </span>
          <span className="step-label">{step.shortTitle || step.title}</span>
        </li>
      ))}
    </ol>
  )
}

export function WizardHeader({ step, index, total, headingRef }) {
  const t = useTranslations('product')
  return (
    <header>
      <p className="muted small">{t('stepCount', { current: index + 1, total })}</p>
      <h2 tabIndex={-1} ref={headingRef}>
        {step.title}
      </h2>
      {step.description && <p className="muted">{step.description}</p>}
    </header>
  )
}

export function WizardStep({ children }) {
  return <div className="wizard-step">{children}</div>
}

export function WizardReview({ entries }) {
  return (
    <dl className="wizard-review">
      {entries.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd dir="auto">{value || '—'}</dd>
        </div>
      ))}
    </dl>
  )
}

export function WizardNavigation({ index, goBack, cancel, busy, blocked, last, finish }) {
  const t = useTranslations('product')
  return (
    <>
      {index > 0 ? (
        <Button type="button" variant="secondary" disabled={busy} onClick={goBack}>
          <ArrowLeft size={16} className="directional" aria-hidden />
          {t('previousStep')}
        </Button>
      ) : (
        cancel
      )}
      <Button type="submit" disabled={busy || blocked}>
        {busy ? t('working') : last ? finish : t('nextStep')}
        {!busy && <ArrowRight size={16} className="directional" aria-hidden />}
      </Button>
    </>
  )
}

export function WizardFooter(props) {
  return (
    <div className="wizard-footer">
      <WizardNavigation {...props} />
    </div>
  )
}

export function Wizard({
  form,
  steps,
  children,
  onFinish,
  footer,
  busy,
  ready,
  cancel,
  finish,
  onStepChange,
}) {
  const [index, setIndex] = useState(0)
  const heading = useRef(null)
  const activated = useRef(false)
  const last = index === steps.length - 1
  const blocked = ready ? !ready(index) : false
  useEffect(() => {
    if (activated.current) heading.current?.focus()
  }, [index])

  async function submit(event) {
    event.preventDefault()
    if (busy || blocked) return
    if (last) {
      await form.handleSubmit(onFinish)(event)
    } else {
      const fields = steps[index].fields || []
      if (!fields.length || (await form.trigger(fields, { shouldFocus: true }))) {
        activated.current = true
        setIndex(index + 1)
        onStepChange?.(index + 1)
      }
    }
  }

  return (
    <div className="wizard wizard-shell">
      <WizardProgress steps={steps} index={index} />
      <form className="card wizard-body" noValidate onSubmit={submit}>
        <WizardHeader step={steps[index]} index={index} total={steps.length} headingRef={heading} />
        <WizardStep>{children(index)}</WizardStep>
        {footer}
        <WizardFooter
          index={index}
          cancel={cancel}
          busy={busy}
          blocked={blocked}
          last={last}
          finish={finish}
          goBack={() => {
            activated.current = true
            setIndex(index - 1)
            onStepChange?.(index - 1)
          }}
        />
      </form>
    </div>
  )
}
