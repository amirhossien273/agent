'use client'

import { useState } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useCopy } from '@/i18n/useCopy'
import { usePermissions } from '@/hooks/usePermissions'
import { useGetBrandProfileQuery, useSaveBrandProfileMutation } from '@/api/brandProfileApi'
import { brandFields, brandProfileSchema } from '@/schemas/brandProfileSchema'
import { Wizard, WizardReview } from '@/components/wizard/Wizard'
import { Button } from '@/components/ui/Button'
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/Dialog'
import { AgentAvatar } from '@/components/agents/AgentCharacter'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'

const essentials = [
  { id: 'name', fields: ['brand_name'] },
  { id: 'description', fields: ['company_description'] },
  { id: 'industry', fields: ['industry'] },
  { id: 'offering', fields: ['services', 'products'] },
  { id: 'audience', fields: ['target_audience'] },
  { id: 'tone', fields: ['brand_tone'] },
  { id: 'guidelines', fields: ['content_guidelines', 'seo_guidelines', 'restricted_terminology'] },
]

export function brandCompletion(profile) {
  const groups = essentials.map((group) => ({
    ...group,
    complete: group.fields.some(
      (field) => typeof profile?.[field] === 'string' && profile[field].trim().length > 0,
    ),
  }))
  const completed = groups.filter((group) => group.complete).length
  return {
    groups,
    completed,
    total: groups.length,
    percent: Math.round((completed / groups.length) * 100),
  }
}

function ReadinessMeter({ profile }) {
  const copy = useCopy()
  const { completed, total, percent } = brandCompletion(profile)
  return (
    <div className="brand-readiness-meter">
      <div className="split">
        <strong className="brand-readiness-percent">
          <bdi>{percent}%</bdi>
        </strong>
        <span className="muted">{copy('brand_readiness_count', { completed, total })}</span>
      </div>
      <progress value={completed} max={total} aria-label={copy('brand_readiness_title')} />
    </div>
  )
}

function BrandCompletionWizard({ site, profile, editAll, close, onSaved }) {
  const copy = useCopy()
  const form = useForm({
    resolver: zodResolver(brandProfileSchema),
    defaultValues: Object.fromEntries(
      brandFields.map((field) => [
        field,
        profile[field] ?? (field === 'primary_language' ? site.language || 'fa' : ''),
      ]),
    ),
  })
  const values = useWatch({ control: form.control })
  const [save, result] = useSaveBrandProfileMutation()
  // Keep the initial step list stable as answers change and progress advances.
  const [groups] = useState(() =>
    brandCompletion(profile).groups.filter((group) => editAll || !group.complete),
  )
  const steps = [
    ...groups.map((group) => ({
      title: copy('brand_question_' + group.id),
      shortTitle: copy('brand_group_' + group.id),
      fields: group.fields,
    })),
    {
      title: copy('brand_review_question'),
      shortTitle: copy('strategy_step_review'),
      description: copy('brand_review_help'),
    },
  ]
  return (
    <Wizard
      form={form}
      steps={steps}
      busy={result.isLoading}
      finish={copy('save_profile')}
      cancel={
        <Button type="button" variant="secondary" onClick={close}>
          {copy('cancel')}
        </Button>
      }
      onFinish={async (body) => {
        try {
          const saved = await save({ id: site.id, body }).unwrap()
          onSaved(saved)
        } catch {
          /* Keep answers visible and show API feedback. */
        }
      }}
      footer={
        result.isError && (
          <p role="alert">{result.error?.message || copy('brand_readiness_error')}</p>
        )
      }
    >
      {(index) => {
        const group = groups[index]
        return group ? (
          <div className="stack">
            <ReadinessMeter profile={values} />
            {group.fields.map((field) => (
              <label key={field}>
                {copy('brand_field_' + field)}
                <textarea
                  dir="auto"
                  className="brand-answer"
                  rows={3}
                  maxLength={4000}
                  {...form.register(field)}
                />
              </label>
            ))}
            <p className="muted">{copy('brand_optional_answer')}</p>
          </div>
        ) : (
          <div className="stack">
            <ReadinessMeter profile={values} />
            <WizardReview
              entries={groups.flatMap((group) =>
                group.fields.map((field) => [copy('brand_field_' + field), values[field]?.trim()]),
              )}
            />
          </div>
        )
      }}
    </Wizard>
  )
}

export function BrandReadiness({ site }) {
  const copy = useCopy()
  const { can } = usePermissions()
  const query = useGetBrandProfileQuery(site.id, { refetchOnMountOrArgChange: true })
  const [open, setOpen] = useState(false)
  const [editAll, setEditAll] = useState(false)
  // Successful mutation invalidates the site's Brand tag; while the new query
  // is refreshing, display the saved profile rather than an outdated percentage.
  const [saved, setSaved] = useState(null)
  const profile = query.isFetching && saved ? saved : query.currentData
  if (query.isError && !profile)
    return (
      <section className="card stack">
        <p role="alert">{copy('brand_readiness_error')}</p>
        <Button variant="secondary" onClick={() => query.refetch()}>
          {copy('workflow_retry')}
        </Button>
      </section>
    )
  if (!profile) return <p role="status">{copy('brand_readiness_loading')}</p>
  const completion = brandCompletion(profile)
  const canEdit = can('editContent')
  return (
    <section className="card stack brand-readiness">
      <div className="split">
        <div className="agent-heading">
          <AgentAvatar agent="workflowAgent" size={60} />
          <div>
            <h2>{copy('brand_readiness_title')}</h2>
            <p className="muted">
              {copy('brand_readiness_site', { site: site.name || site.url || '' })}
            </p>
          </div>
        </div>
        {canEdit && (
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button
                type="button"
                variant="secondary"
                onClick={() => setEditAll(completion.percent === 100)}
              >
                {copy(completion.percent === 100 ? 'brand_edit_answers' : 'brand_complete_answers')}
              </Button>
            </DialogTrigger>
            <DialogContent className="seo-history-panel brand-readiness-dialog">
              <div className="split">
                <DialogTitle>{copy('brand_readiness_title')}</DialogTitle>
                <DialogClose asChild>
                  <Button variant="icon" aria-label={copy('seo_history_close')}>
                    <MaterialSymbol name="close" size={22} />
                  </Button>
                </DialogClose>
              </div>
              <DialogDescription>{copy('brand_readiness_help')}</DialogDescription>
              {open && (
                <BrandCompletionWizard
                  key={site.id}
                  site={site}
                  profile={profile}
                  editAll={editAll}
                  close={() => setOpen(false)}
                  onSaved={(result) => {
                    setSaved(result)
                    setOpen(false)
                  }}
                />
              )}
            </DialogContent>
          </Dialog>
        )}
      </div>
      <ReadinessMeter profile={profile} />
      <p className="muted">{copy('brand_readiness_help')}</p>
      <ul className="brand-readiness-checklist">
        {completion.groups.map(({ id, complete }) => (
          <li key={id} data-complete={complete}>
            <MaterialSymbol name={complete ? 'check_circle' : 'radio_button_unchecked'} size={19} />
            <span>{copy('brand_group_' + id)}</span>
            <span className="muted small">
              {copy(complete ? 'brand_group_done' : 'brand_group_missing')}
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}
