'use client'

import Link from 'next/link'
import { useState, useRef } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { z } from 'zod'
import { zodResolver } from '@hookform/resolvers/zod'
import { useCopy } from '@/i18n/useCopy'
import { AgentAvatar } from '@/components/agents/AgentCharacter'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { Button } from '@/components/ui/Button'
import { Wizard, WizardReview } from '@/components/wizard/Wizard'
import { BrandReadiness } from './BrandReadiness'
import { WorkflowRunReport } from './WorkflowRunReport'
import {
  useCreateWorkflowMutation,
  useGetWorkflowsQuery,
  useGetWorkflowRunsQuery,
} from '@/api/workflowApi'
import { usePermissions } from '@/hooks/usePermissions'
import { routes } from '@/constants/routes'

const goals = [
  { id: 'launch', icon: 'web', runAudit: false, interval: 0 },
  { id: 'visibility', icon: 'travel_explore', runAudit: true, interval: 7 },
  { id: 'customers', icon: 'groups', runAudit: true, interval: 7 },
]
const schema = z.object({
  goal: z.string().trim().min(1).max(1000),
  mode: z.enum(['launch', 'visibility', 'customers']),
  interval: z.union([z.literal(0), z.literal(7), z.literal(30)]),
  runAudit: z.boolean(),
  approvalPolicy: z.enum(['review', 'drafts']),
  collection: z.enum(['pages', 'posts']),
})

function Choice({ selected, icon, title, description, onClick }) {
  return (
    <button type="button" className="seo-choice" aria-pressed={selected} onClick={onClick}>
      <MaterialSymbol name={icon} size={28} />
      <strong>{title}</strong>
      {description && <span>{description}</span>}
      {selected && <MaterialSymbol name="check_circle" size={20} className="seo-choice-check" />}
    </button>
  )
}

export function ArcoFirstWizard({ site, onCreated, onSkip }) {
  const copy = useCopy()
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      goal: '',
      mode: '',
      interval: 0,
      runAudit: false,
      collection: 'pages',
      approvalPolicy: 'review',
    },
  })
  const values = useWatch({ control: form.control })
  const [create, result] = useCreateWorkflowMutation()
  const submitting = useRef(false)
  const [localError, setLocalError] = useState('')
  const steps = [
    {
      title: copy('arco_goal_question', { site: site.name || site.url || '' }),
      shortTitle: copy('strategy_step_goal'),
      description: copy('arco_goal_help'),
      fields: ['goal', 'mode'],
    },
    {
      title: copy('arco_plan_question'),
      shortTitle: copy('workflow_steps'),
      description: copy('arco_plan_help'),
    },
    { title: copy('arco_schedule_question'), shortTitle: copy('workflow_schedule') },
    {
      title: copy('arco_review_question'),
      shortTitle: copy('strategy_step_review'),
      description: copy('arco_review_help'),
    },
  ]
  function choose(goal) {
    form.setValue('mode', goal.id, { shouldValidate: true })
    form.setValue('goal', copy('arco_goal_' + goal.id + '_text'), { shouldValidate: true })
    form.setValue('runAudit', goal.runAudit)
    form.setValue('interval', goal.interval)
  }
  async function submit(body) {
    if (submitting.current) return
    submitting.current = true
    setLocalError('')
    try {
      const row = await create({
        site: site.id,
        key: 'arco-first-' + site.id,
        body: {
          name: copy('arco_workflow_' + body.mode),
          goal: body.goal,
          interval_days: body.interval,
          run_audit: body.runAudit,
          collection: body.collection,
          run_growth: false,
          approval_policy: body.approvalPolicy,
          item_count: 5,
          start_at: null,
        },
      }).unwrap()
      onCreated(row)
    } catch (error) {
      setLocalError(error?.message || error?.data?.error?.message || copy('workflow_error'))
    } finally {
      submitting.current = false
    }
  }
  const plan = [
    ...(values.runAudit ? [['seoAgent', 'arco_step_seo']] : []),
    ['strategyAgent', 'arco_step_strategy'],
    [
      'assistant',
      values.approvalPolicy === 'drafts' ? 'arco_step_content_auto' : 'arco_step_content',
    ],
  ]
  const stageList = (
    <ol className="arco-plan-list">
      {plan.map(([agent, label]) => (
        <li key={agent}>
          <AgentAvatar agent={agent} size={52} />
          <span>{copy(label)}</span>
        </li>
      ))}
    </ol>
  )
  return (
    <section className="arco-start stack">
      <div className="agent-heading">
        <AgentAvatar agent="workflowAgent" size={84} />
        <div>
          <h2>{copy('arco_welcome')}</h2>
          <p className="muted">{copy('arco_welcome_help')}</p>
        </div>
      </div>
      <BrandReadiness key={site.id} site={site} />
      <div className="strategy-conversation">
        <Wizard
          form={form}
          steps={steps}
          busy={result.isLoading}
          ready={(index) => index !== 0 || Boolean(values.mode && values.goal?.trim())}
          finish={copy('arco_confirm')}
          onFinish={submit}
          cancel={
            <Button type="button" variant="secondary" onClick={onSkip}>
              {copy('arco_skip')}
            </Button>
          }
          footer={localError && <p role="alert">{localError}</p>}
        >
          {(index) => (
            <div className="stack seo-wizard-step">
              {index === 0 && (
                <>
                  <div className="strategy-goal-options">
                    {goals.map((goal) => (
                      <Choice
                        key={goal.id}
                        selected={values.mode === goal.id}
                        icon={goal.icon}
                        title={copy('arco_goal_' + goal.id)}
                        description={copy('arco_goal_' + goal.id + '_help')}
                        onClick={() => choose(goal)}
                      />
                    ))}
                  </div>
                  <label>
                    {copy('workflow_goal_input')}
                    <textarea
                      className="strategy-goal-input"
                      rows={4}
                      maxLength={1000}
                      {...form.register('goal')}
                    />
                  </label>
                  {!values.mode && <p className="muted">{copy('arco_choose_goal')}</p>}
                </>
              )}
              {index === 1 && (
                <>
                  <div className="seo-choice-grid">
                    <Choice
                      selected={values.runAudit}
                      icon="search"
                      title={copy('arco_audit_first')}
                      description={copy('arco_audit_first_help')}
                      onClick={() => form.setValue('runAudit', true)}
                    />
                    <Choice
                      selected={!values.runAudit}
                      icon="assignment"
                      title={copy('arco_strategy_first')}
                      description={copy('arco_strategy_first_help')}
                      onClick={() => form.setValue('runAudit', false)}
                    />
                  </div>
                  {values.runAudit && (
                    <label>
                      {copy('seo_audit_collection')}
                      <select {...form.register('collection')}>
                        <option value="pages">{copy('seo_audit_pages')}</option>
                        <option value="posts">{copy('seo_audit_posts')}</option>
                      </select>
                    </label>
                  )}
                  {stageList}
                  <p className="muted">{copy('arco_growth_later')}</p>
                </>
              )}
              {index === 2 && (
                <div className="stack">
                  <div className="seo-choice-grid">
                    {[0, 7, 30].map((n) => (
                      <Choice
                        key={n}
                        selected={values.interval === n}
                        icon="calendar_month"
                        title={copy('workflow_every_' + n)}
                        onClick={() => form.setValue('interval', n)}
                      />
                    ))}
                  </div>
                  <h3>{copy('workflow_policy_question')}</h3>
                  <div className="seo-choice-grid">
                    <Choice
                      selected={values.approvalPolicy === 'review'}
                      icon="fact_check"
                      title={copy('workflow_policy_review')}
                      description={copy('workflow_policy_review_help')}
                      onClick={() => form.setValue('approvalPolicy', 'review')}
                    />
                    <Choice
                      selected={values.approvalPolicy === 'drafts'}
                      icon="auto_awesome"
                      title={copy('workflow_policy_drafts')}
                      description={copy('workflow_policy_drafts_help')}
                      onClick={() => form.setValue('approvalPolicy', 'drafts')}
                    />
                  </div>
                </div>
              )}
              {index === 3 && (
                <>
                  <WizardReview
                    entries={[
                      [copy('website_name'), site.name || site.url],
                      [copy('strategy_goal'), values.goal],
                      [copy('workflow_name'), copy('arco_workflow_' + values.mode)],
                      [copy('workflow_schedule'), copy('workflow_every_' + values.interval)],
                      [copy('strategy_count'), '5'],
                      [
                        copy('workflow_policy_question'),
                        copy('workflow_policy_' + values.approvalPolicy),
                      ],
                      ...(values.runAudit
                        ? [
                            [
                              copy('seo_audit_collection'),
                              copy(
                                values.collection === 'pages'
                                  ? 'seo_audit_pages'
                                  : 'seo_audit_posts',
                              ),
                            ],
                          ]
                        : []),
                    ]}
                  />
                  {stageList}
                  <p>
                    {copy(
                      values.approvalPolicy === 'drafts'
                        ? 'workflow_policy_drafts_help'
                        : 'workflow_review_help',
                    )}
                  </p>
                </>
              )}
            </div>
          )}
        </Wizard>
      </div>
    </section>
  )
}

function LatestArcoReport({ workflow }) {
  const copy = useCopy()
  const query = useGetWorkflowRunsQuery(
    { id: workflow.id, page: 1, limit: 1 },
    { pollingInterval: 30000 },
  )
  const run = query.currentData?.items?.[0]
  return (
    <section className="card stack">
      <div className="split">
        <h2>
          {copy('workflow_report_title')} · {workflow.name}
        </h2>
        <Link className="secondary" href={routes.workflows}>
          {copy('arco_track')}
        </Link>
      </div>
      {workflow.active && workflow.next_run_at && (
        <p className="muted">
          {copy('workflow_next')}: {new Date(workflow.next_run_at).toLocaleString()}
        </p>
      )}
      {query.isError && <p role="alert">{copy('workflow_connection_error')}</p>}
      {run ? <WorkflowRunReport run={run} /> : <p>{copy('workflow_pending')}</p>}
    </section>
  )
}

export function ArcoStart({ site, initiallyOpen = false, onSkip }) {
  const copy = useCopy()
  const { can } = usePermissions()
  const eligible = Boolean(site?.id && site.connection_status === 'connected' && can('reviewTasks'))
  const query = useGetWorkflowsQuery(
    { website_id: site?.id, page: 1, limit: 1 },
    { skip: !eligible },
  )
  const [open, setOpen] = useState(initiallyOpen)
  const [created, setCreated] = useState(null)
  const [dismissed, setDismissed] = useState(false)
  function skip() {
    setOpen(false)
    if (onSkip) onSkip()
    else setDismissed(true)
  }
  if (!eligible || dismissed) return null
  if (created)
    return (
      <section className="card arco-start-banner">
        <AgentAvatar agent="workflowAgent" size={84} />
        <div className="stack">
          <h2>{copy('arco_created')}</h2>
          <p>{created.name}</p>
          <Link className="primary" href={routes.workflows}>
            {copy('arco_track')}
          </Link>
        </div>
      </section>
    )
  if (query.isError)
    return initiallyOpen ? (
      <section className="card stack">
        <p role="alert">{copy('workflow_connection_error')}</p>
        <Button variant="secondary" onClick={() => query.refetch()}>
          {copy('workflow_retry')}
        </Button>
        <Button variant="secondary" onClick={skip}>
          {copy('arco_skip')}
        </Button>
      </section>
    ) : null
  if (!query.currentData)
    return initiallyOpen ? <p role="status">{copy('strategy_loading')}</p> : null
  if (query.currentData.total > 0)
    return initiallyOpen ? (
      <section className="card stack">
        <p>{copy('arco_existing')}</p>
        <Link className="primary" href={routes.workflows}>
          {copy('arco_track')}
        </Link>
        <Button variant="secondary" onClick={skip}>
          {copy('arco_skip')}
        </Button>
      </section>
    ) : query.currentData.items?.[0] ? (
      <LatestArcoReport workflow={query.currentData.items[0]} />
    ) : null
  if (open) return <ArcoFirstWizard site={site} onCreated={setCreated} onSkip={skip} />
  return (
    <section className="card arco-start-banner">
      <AgentAvatar agent="workflowAgent" size={84} />
      <div className="stack">
        <h2>{copy('arco_banner_title', { site: site.name || site.url || '' })}</h2>
        <p>{copy('arco_welcome_help')}</p>
        <Button type="button" onClick={() => setOpen(true)}>
          {copy('arco_start')}
        </Button>
      </div>
    </section>
  )
}
