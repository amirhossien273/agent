'use client'

import { useState } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { z } from 'zod'
import { zodResolver } from '@hookform/resolvers/zod'
import { useCopy } from '@/i18n/useCopy'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { Button } from '@/components/ui/Button'
import { Wizard, WizardReview } from '@/components/wizard/Wizard'

const schema = z.object({
  source: z.enum(['search_console', 'analytics', 'latest']),
  start: z.string(),
  end: z.string(),
})

const maxBytes = 2 * 1024 * 1024
const validFile = (file) =>
  file && /\.csv$/i.test(file.name) && file.size > 0 && file.size <= maxBytes

function Choice({ selected, icon, title, description, onClick }) {
  return (
    <button type="button" className="seo-choice" aria-pressed={selected} onClick={onClick}>
      <MaterialSymbol name={icon} size={28} />
      <strong>{title}</strong>
      <span>{description}</span>
      {selected && <MaterialSymbol name="check_circle" size={20} className="seo-choice-check" />}
    </button>
  )
}

export function GrowthWizard({ site, latest, busy, onFinish }) {
  const copy = useCopy()
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: { source: '', start: '', end: '' },
  })
  const { control, register, setValue } = form
  const source = useWatch({ control, name: 'source' })
  const start = useWatch({ control, name: 'start' })
  const end = useWatch({ control, name: 'end' })
  const [current, setCurrent] = useState(null)
  const [previous, setPrevious] = useState(null)
  const [compare, setCompare] = useState(false)
  const [fileError, setFileError] = useState('')
  const [savedImport, setSavedImport] = useState(null)
  const reuse = source === 'latest'
  const selected = reuse ? savedImport : null
  const today = new Date().toISOString().slice(0, 10)
  const validDates =
    Boolean(start && end) &&
    start >= '2000-01-01' &&
    end <= today &&
    end >= start &&
    (Date.parse(end) - Date.parse(start)) / 86400000 < 366

  function choose(value) {
    if (source !== value) {
      setCurrent(null)
      setPrevious(null)
      setCompare(false)
      setFileError('')
    }
    setSavedImport(value === 'latest' ? latest : null)
    setValue('source', value, { shouldValidate: true })
  }

  function chooseFile(event, setter) {
    const file = event.target.files?.[0]
    if (file && !validFile(file)) {
      setter(null)
      event.target.value = ''
      setFileError(copy('growth_wizard_file_error'))
    } else {
      setter(file || null)
      setFileError('')
    }
  }

  const steps = [
    {
      title: copy('growth_wizard_source_question', { site: site.name || site.url || '' }),
      shortTitle: copy('growth_csv_source'),
      fields: ['source'],
      description: copy('growth_csv_help'),
    },
    ...(!reuse
      ? [
          {
            title: copy('growth_wizard_dates_question'),
            shortTitle: copy('growth_wizard_dates_step'),
            description: copy('growth_wizard_dates_help'),
          },
          {
            title: copy('growth_wizard_file_question'),
            shortTitle: copy('growth_wizard_file_step'),
            description: copy(
              source === 'analytics' ? 'growth_csv_ga_columns' : 'growth_csv_gsc_columns',
            ),
          },
          {
            title: copy('growth_wizard_compare_question'),
            shortTitle: copy('growth_wizard_compare_step'),
            description: copy('growth_csv_previous_help'),
          },
        ]
      : []),
    {
      title: copy('growth_wizard_review_question'),
      shortTitle: copy('seo_wizard_review_step'),
      description: copy('growth_wizard_review_help'),
    },
  ]
  const sourceLabel = source ? copy('growth_source_' + (selected?.source || source)) : ''
  const period = reuse ? selected?.period_start + ' – ' + selected?.period_end : start + ' – ' + end
  const review = [
    [copy('growth_csv_source'), sourceLabel],
    [copy('growth_wizard_dates_step'), period],
    [copy('growth_csv_current'), reuse ? copy('growth_csv_latest') : current?.name],
    ...(!reuse
      ? [[copy('growth_csv_previous'), compare ? previous?.name : copy('growth_wizard_no_compare')]]
      : []),
  ]
  function ready(index) {
    if (index === 0)
      return reuse ? Boolean(selected) : ['search_console', 'analytics'].includes(source)
    if (reuse) return Boolean(selected)
    if (index === 1) return validDates
    if (index === 2) return Boolean(current)
    return Boolean(current && validDates && (!compare || previous))
  }
  return (
    <div className="seo-conversation">
      <Wizard
        form={form}
        steps={steps}
        ready={ready}
        busy={busy}
        finish={copy('growth_csv_analyze')}
        onStepChange={() => setFileError('')}
        onFinish={(values) =>
          onFinish({
            ...values,
            current,
            previous: compare ? previous : null,
            savedImport: selected,
          })
        }
      >
        {(index) => (
          <div className="seo-wizard-step stack">
            {index > 0 && index < steps.length - 1 && (
              <ul className="seo-answer-list" aria-label={copy('seo_wizard_answers')}>
                {review.slice(0, index).map(([label, answer]) => (
                  <li key={label}>
                    <span>{label}</span>
                    <bdi>{answer}</bdi>
                  </li>
                ))}
              </ul>
            )}
            {index === 0 && (
              <div className="seo-choice-grid">
                <Choice
                  selected={source === 'search_console'}
                  icon="search"
                  title="Google Search Console"
                  description={copy('growth_wizard_gsc_help')}
                  onClick={() => choose('search_console')}
                />
                <Choice
                  selected={source === 'analytics'}
                  icon="analytics"
                  title="Google Analytics 4"
                  description={copy('growth_wizard_ga_help')}
                  onClick={() => choose('analytics')}
                />
                {latest && (
                  <Choice
                    selected={reuse}
                    icon="history"
                    title={copy('growth_csv_latest')}
                    description={
                      copy('growth_source_' + latest.source) +
                      ' · ' +
                      latest.period_start +
                      ' – ' +
                      latest.period_end
                    }
                    onClick={() => choose('latest')}
                  />
                )}
              </div>
            )}
            {!reuse && index === 1 && (
              <div className="filters">
                <label>
                  {copy('growth_csv_start')}
                  <input type="date" min="2000-01-01" max={today} {...register('start')} />
                </label>
                <label>
                  {copy('growth_csv_end')}
                  <input type="date" min={start || '2000-01-01'} max={today} {...register('end')} />
                </label>
                {start && end && !validDates && (
                  <p role="alert">{copy('growth_wizard_date_error')}</p>
                )}
              </div>
            )}
            {!reuse && index === 2 && (
              <>
                {!current && (
                  <label>
                    {copy('growth_csv_current')}
                    <input
                      type="file"
                      accept=".csv,text/csv"
                      onChange={(e) => chooseFile(e, setCurrent)}
                    />
                  </label>
                )}
                {current && (
                  <div className="split">
                    <bdi>{current.name}</bdi>
                    <Button type="button" variant="secondary" onClick={() => setCurrent(null)}>
                      {copy('growth_wizard_remove_file')}
                    </Button>
                  </div>
                )}
                {fileError && <p role="alert">{fileError}</p>}
              </>
            )}
            {!reuse && index === 3 && (
              <>
                <div className="seo-choice-grid">
                  <Choice
                    selected={!compare}
                    icon="description"
                    title={copy('growth_wizard_no_compare')}
                    description={copy('growth_wizard_no_compare_help')}
                    onClick={() => {
                      setCompare(false)
                      setPrevious(null)
                      setFileError('')
                    }}
                  />
                  <Choice
                    selected={compare}
                    icon="compare_arrows"
                    title={copy('growth_wizard_compare_step')}
                    description={copy('growth_wizard_compare_help')}
                    onClick={() => setCompare(true)}
                  />
                </div>
                {compare && (
                  <>
                    {!previous && (
                      <label>
                        {copy('growth_csv_previous')}
                        <input
                          type="file"
                          accept=".csv,text/csv"
                          onChange={(e) => chooseFile(e, setPrevious)}
                        />
                      </label>
                    )}
                    {previous && (
                      <div className="split">
                        <bdi>{previous.name}</bdi>
                        <Button type="button" variant="secondary" onClick={() => setPrevious(null)}>
                          {copy('growth_wizard_remove_file')}
                        </Button>
                      </div>
                    )}
                    {fileError && <p role="alert">{fileError}</p>}
                  </>
                )}
              </>
            )}
            {index === steps.length - 1 && <WizardReview entries={review} />}
          </div>
        )}
      </Wizard>
    </div>
  )
}
