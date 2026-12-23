'use client'

import { useState } from 'react'
import { useWatch } from 'react-hook-form'
import { useCopy } from '@/i18n/useCopy'
import { useGetSeoTargetsQuery } from '@/api/websiteApi'
import { Button } from '@/components/ui/Button'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { Wizard, WizardReview } from '@/components/wizard/Wizard'

const defaultChecks = [
  'title',
  'meta_description',
  'keyword',
  'content_quality',
  'search_intent',
  'headings',
  'readability',
  'internal_links',
  'image_alt',
  'slug',
]

export function SeoAuditWizard({ form, site, busy, onFinish }) {
  const copy = useCopy()
  const {
    register,
    control,
    setValue,
    formState: { errors },
  } = form
  const collection = useWatch({ control, name: 'collection' })
  const remoteIds = useWatch({ control, name: 'remote_ids' }) || []
  const keyword = useWatch({ control, name: 'keyword' })
  const criteriaValue = useWatch({ control, name: 'criteria' })
  const criteria = (criteriaValue || '')
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
  const [targetMode, setTargetMode] = useState('selected')
  const [activeStep, setActiveStep] = useState(0)
  const [selectedTargets, setSelectedTargets] = useState({})
  const [page, setPage] = useState(1)
  const [draft, setDraft] = useState('')
  const items = useGetSeoTargetsQuery(
    { id: site.id, collection, page, limit: 20 },
    { skip: activeStep !== 1 || targetMode !== 'selected', refetchOnMountOrArgChange: true },
  )
  const steps = [
    {
      title: copy('seo_wizard_kind_question'),
      shortTitle: copy('seo_wizard_kind_step'),
      fields: ['collection'],
      description: copy('seo_wizard_kind_help'),
    },
    {
      title: copy('seo_wizard_target_question'),
      shortTitle: copy('seo_wizard_target_step'),
      fields: ['remote_ids'],
      description: copy('seo_wizard_target_help'),
    },
    {
      title: copy('seo_wizard_keyword_question'),
      shortTitle: copy('seo_wizard_keyword_step'),
      fields: ['keyword'],
      description: copy('seo_wizard_keyword_help'),
    },
    {
      title: copy('seo_wizard_criteria_question'),
      shortTitle: copy('seo_wizard_criteria_step'),
      fields: ['criteria'],
      description: copy('seo_wizard_criteria_help'),
    },
    {
      title: copy('seo_wizard_review_question'),
      shortTitle: copy('seo_wizard_review_step'),
      description: copy('seo_wizard_review_help'),
    },
  ]
  const collectionLabel = copy(collection === 'pages' ? 'seo_audit_pages' : 'seo_audit_posts')
  const targetLabel =
    targetMode === 'all'
      ? copy('seo_audit_all')
      : copy('seo_wizard_selected_count', { count: remoteIds.length })
  const keywordLabel = keyword?.trim() || copy('seo_wizard_keyword_auto')
  const criteriaLabel = copy('seo_wizard_criteria_count', { count: criteria.length })
  const answers = [collectionLabel, targetLabel, keywordLabel, criteriaLabel]
  const canAdd = criteria.length < 10 && Boolean(draft.trim()) && !criteria.includes(draft.trim())
  function chooseCollection(value) {
    if (collection === value) return
    setValue('collection', value, { shouldValidate: true })
    setValue('remote_ids', [])
    setTargetMode('selected')
    setSelectedTargets({})
    setPage(1)
  }
  function chooseTarget(mode) {
    setTargetMode(mode)
    if (mode === 'all') {
      setValue('remote_ids', [])
      setSelectedTargets({})
    }
  }
  function toggleTarget(row) {
    const id = Number(row.id)
    if (!Number.isSafeInteger(id) || id <= 0) return
    const next = remoteIds.includes(id)
      ? remoteIds.filter((value) => value !== id)
      : [...remoteIds, id]
    if (next.length > 1000) return
    setValue('remote_ids', next, { shouldValidate: true })
    setSelectedTargets((previous) => {
      const result = { ...previous }
      if (remoteIds.includes(id)) delete result[id]
      else
        result[id] = {
          title: row.title?.rendered || row.title?.raw || '#' + id,
          url: row.link || '',
        }
      return result
    })
  }
  function addCriterion() {
    if (!canAdd) return
    setValue('criteria', [...criteria, draft.trim()].join('\n'), { shouldValidate: true })
    setDraft('')
  }

  return (
    <div className="seo-conversation">
      <div className="seo-agent-message">
        <span className="seo-agent-avatar" aria-hidden="true" />
        <p>{copy('seo_wizard_intro', { site: site.name || '' })}</p>
      </div>
      <Wizard
        form={form}
        steps={steps}
        busy={busy}
        finish={copy('seo_audit_run')}
        ready={(index) =>
          (index !== 1 ||
            targetMode === 'all' ||
            (targetMode === 'selected' && remoteIds.length > 0)) &&
          (index !== 3 || !draft.trim())
        }
        onStepChange={setActiveStep}
        onFinish={onFinish}
      >
        {(index) => (
          <div className="seo-wizard-step stack">
            {index > 0 && (
              <ul className="seo-answer-list" aria-label={copy('seo_wizard_answers')}>
                {answers.slice(0, index).map((answer, position) => (
                  <li key={position}>
                    <span>{steps[position].shortTitle}</span>
                    <bdi>{answer}</bdi>
                  </li>
                ))}
              </ul>
            )}
            {index === 0 && (
              <div className="seo-choice-grid">
                <Choice
                  pressed={collection === 'pages'}
                  icon="description"
                  label={copy('seo_audit_pages')}
                  description={copy('seo_wizard_pages_help')}
                  onClick={() => chooseCollection('pages')}
                />
                <Choice
                  pressed={collection === 'posts'}
                  icon="article"
                  label={copy('seo_audit_posts')}
                  description={copy('seo_wizard_posts_help')}
                  onClick={() => chooseCollection('posts')}
                />
              </div>
            )}
            {index === 1 && (
              <>
                <div className="seo-choice-grid">
                  <Choice
                    pressed={targetMode === 'selected'}
                    icon="search"
                    label={copy('seo_wizard_multiple')}
                    description={copy('seo_wizard_multiple_help')}
                    onClick={() => chooseTarget('selected')}
                  />
                  <Choice
                    pressed={targetMode === 'all'}
                    icon="analytics"
                    label={copy('seo_audit_all')}
                    description={copy('seo_wizard_all_help')}
                    onClick={() => chooseTarget('all')}
                  />
                </div>
                {targetMode === 'selected' && (
                  <div className="stack">
                    <div className="split">
                      <p className="seo-selection">{targetLabel}</p>
                      <Button
                        type="button"
                        variant="secondary"
                        disabled={items.isFetching}
                        onClick={() => items.refetch()}
                      >
                        {copy('seo_wizard_refresh_wp')}
                      </Button>
                    </div>
                    <p className="muted">
                      {copy('seo_wizard_direct_wp', { site: site.name || site.url || '' })}
                    </p>
                    {remoteIds.length >= 1000 && (
                      <p role="status">{copy('seo_wizard_selection_limit')}</p>
                    )}
                    {items.isError ? (
                      <p role="alert">{copy('seo_audit_page_error')}</p>
                    ) : items.isFetching ? (
                      <p>{copy('seo_wizard_loading')}</p>
                    ) : null}
                    <div className="seo-target-list" aria-label={copy('seo_audit_target')}>
                      {(items.currentData?.items || []).map((row) => {
                        const title = row.title?.rendered || row.title?.raw || String(row.id)
                        return (
                          <button
                            key={row.id}
                            type="button"
                            className="seo-target"
                            aria-pressed={remoteIds.includes(Number(row.id))}
                            disabled={
                              remoteIds.length >= 1000 && !remoteIds.includes(Number(row.id))
                            }
                            onClick={() => toggleTarget(row)}
                          >
                            <span className="seo-target-details">
                              <bdi>{title}</bdi>
                              <bdi className="seo-target-url">{row.link || '#' + row.id}</bdi>
                            </span>
                            <MaterialSymbol
                              name={
                                remoteIds.includes(Number(row.id))
                                  ? 'check_box'
                                  : 'check_box_outline_blank'
                              }
                              size={22}
                            />
                          </button>
                        )
                      })}
                      {!items.isFetching && !items.isError && !items.currentData?.items?.length && (
                        <p>{copy('seo_wizard_empty')}</p>
                      )}
                    </div>
                    <div className="split">
                      <Button
                        type="button"
                        variant="secondary"
                        disabled={page === 1}
                        onClick={() => setPage(page - 1)}
                      >
                        {copy('seo_audit_previous')}
                      </Button>
                      <span>
                        {page} / {items.currentData?.pages || 1}
                      </span>
                      <Button
                        type="button"
                        variant="secondary"
                        disabled={page >= (items.currentData?.pages || 1)}
                        onClick={() => setPage(page + 1)}
                      >
                        {copy('seo_audit_next')}
                      </Button>
                    </div>
                    {remoteIds.length > 0 && (
                      <ul
                        className="seo-criteria-list"
                        aria-label={copy('seo_wizard_selected_pages')}
                      >
                        {remoteIds.map((id) => (
                          <li key={id}>
                            <bdi>{selectedTargets[id]?.title || '#' + id}</bdi>
                            <button
                              type="button"
                              className="icon"
                              aria-label={copy('seo_wizard_remove', {
                                criterion: selectedTargets[id]?.title || id,
                              })}
                              onClick={() => toggleTarget({ id })}
                            >
                              <MaterialSymbol name="close" size={18} />
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                )}
              </>
            )}
            {index === 2 && (
              <div className="stack">
                <label>
                  {copy('seo_audit_keyword')}
                  <input
                    dir="auto"
                    maxLength={180}
                    placeholder={copy('seo_wizard_keyword_placeholder')}
                    {...register('keyword')}
                  />
                </label>
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => setValue('keyword', '', { shouldValidate: true })}
                >
                  {copy('seo_wizard_keyword_auto')}
                </Button>
                {errors.keyword && <p role="alert">{errors.keyword.message}</p>}
              </div>
            )}
            {index === 3 && (
              <div className="stack">
                <details>
                  <summary>{copy('seo_audit_default_checks')}</summary>
                  <ul className="seo-check-list">
                    {defaultChecks.map((id) => (
                      <li key={id}>
                        <MaterialSymbol name="check_circle" size={18} />
                        {copy('seo_criterion_' + id)}
                      </li>
                    ))}
                  </ul>
                </details>
                <ul className="seo-criteria-list">
                  {criteria.map((criterion, position) => (
                    <li key={criterion}>
                      <bdi>{criterion}</bdi>
                      <button
                        type="button"
                        className="icon"
                        aria-label={copy('seo_wizard_remove', { criterion })}
                        onClick={() =>
                          setValue(
                            'criteria',
                            criteria.filter((_, i) => i !== position).join('\n'),
                            { shouldValidate: true },
                          )
                        }
                      >
                        <MaterialSymbol name="close" size={18} />
                      </button>
                    </li>
                  ))}
                </ul>
                <label>
                  {copy('seo_wizard_add_criterion')}
                  <input
                    dir="auto"
                    maxLength={300}
                    value={draft}
                    onChange={(event) => setDraft(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter') {
                        event.preventDefault()
                        addCriterion()
                      }
                    }}
                  />
                </label>
                <Button type="button" variant="secondary" disabled={!canAdd} onClick={addCriterion}>
                  {copy('seo_wizard_add')}
                </Button>
                {draft.trim() && <p className="muted">{copy('seo_wizard_pending_criterion')}</p>}
                {errors.criteria && <p role="alert">{copy('seo_audit_criteria_error')}</p>}
                <p className="muted">{criteriaLabel}</p>
              </div>
            )}
            {index === 4 && (
              <>
                <WizardReview
                  entries={[
                    [copy('seo_wizard_kind_step'), collectionLabel],
                    [copy('seo_wizard_target_step'), targetLabel],
                    [copy('seo_wizard_keyword_step'), keywordLabel],
                    [copy('seo_wizard_criteria_step'), criteriaLabel],
                  ]}
                />
                {remoteIds.length > 0 && (
                  <ul className="seo-review-targets">
                    {remoteIds.map((id) => (
                      <li key={id}>
                        <bdi>{selectedTargets[id]?.title || '#' + id}</bdi>
                        <bdi className="seo-target-url">{selectedTargets[id]?.url || '#' + id}</bdi>
                      </li>
                    ))}
                  </ul>
                )}
                {criteria.length > 0 && (
                  <ul className="seo-check-list">
                    {criteria.map((criterion) => (
                      <li key={criterion}>
                        <bdi>{criterion}</bdi>
                      </li>
                    ))}
                  </ul>
                )}
                <p className="seo-selection">{copy('seo_wizard_read_only')}</p>
              </>
            )}
          </div>
        )}
      </Wizard>
    </div>
  )
}

function Choice({ pressed, icon, label, description, onClick }) {
  return (
    <button type="button" className="seo-choice" aria-pressed={pressed} onClick={onClick}>
      <MaterialSymbol name={icon} size={28} />
      <strong>{label}</strong>
      <span>{description}</span>
      {pressed && <MaterialSymbol name="check_circle" size={20} className="seo-choice-check" />}
    </button>
  )
}
