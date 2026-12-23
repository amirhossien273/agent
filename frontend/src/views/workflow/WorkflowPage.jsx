'use client'

import Link from 'next/link'
import { Component, useState, useRef, useEffect } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { ArcoSuggestions } from '@/components/workflows/ArcoSuggestions'
import { ArcoSitePreparation } from '@/components/workflows/ArcoSitePreparation'
import { WorkflowRunReport } from '@/components/workflows/WorkflowRunReport'
import { AgentHeading } from '@/components/agents/AgentCharacter'
import { useCopy } from '@/i18n/useCopy'
import { useWebsiteContext } from '@/hooks/useWebsiteContext'
import { usePermissions } from '@/hooks/usePermissions'
import { TaskLink } from '@/components/common'
import { Button } from '@/components/ui/Button'
import { Wizard, WizardReview } from '@/components/wizard/Wizard'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { useGetStrategyQuery } from '@/api/strategyApi'
import {
  useGetWorkflowsQuery,
  useGetWorkflowRunsQuery,
  useCreateWorkflowMutation,
  usePatchWorkflowMutation,
  useApproveWorkflowMutation,
} from '@/api/workflowApi'
import { routes } from '@/constants/routes'

function workflowError(error, copy) {
  const code = error?.code || error?.data?.error?.code
  if (
    [
      'wordpress_connection',
      'wordpress_dns',
      'wordpress_permissions',
      'credentials_missing',
      'wordpress_authentication',
    ].includes(code)
  ) {
    return copy('workflow_wordpress_error')
  }
  if (code === 'workflow_policy_busy') return copy('workflow_policy_busy')
  if (
    code === 'api_unavailable' ||
    ['FETCH_ERROR', 'TIMEOUT_ERROR', 'PARSING_ERROR'].includes(error?.status)
  ) {
    return copy('workflow_connection_error')
  }
  return error?.message || error?.data?.error?.message || copy('workflow_error')
}

function QueryFailure({ query }) {
  const copy = useCopy()
  return (
    <div className="card stack" role="alert">
      <p>{workflowError(query.error, copy)}</p>
      <div>
        <Button variant="secondary" disabled={query.isFetching} onClick={() => query.refetch?.()}>
          {copy('workflow_retry')}
        </Button>
      </div>
    </div>
  )
}

class WorkflowErrorBoundary extends Component {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (this.state.failed)
      return (
        <div className="card stack" role="alert">
          <h2>{this.props.title}</h2>
          <p>{this.props.message}</p>
          <div>
            <Button onClick={() => window.location.reload()}>{this.props.reload}</Button>
          </div>
        </div>
      )
    return this.props.children
  }
}

function WorkflowWizard({ site, onCreated }) {
  const copy = useCopy()
  const form = useForm({
    defaultValues: {
      name: '',
      goal: '',
      audience: '',
      interval_days: 0,
      start_at: '',
      approval_policy: 'review',
      run_audit: true,
      run_growth: false,
      growth_days: 28,
      growth_source: 'csv',
      collection: 'pages',
      keyword: '',
      item_count: 5,
    },
  })
  const values = useWatch({ control: form.control })
  const key = useRef(null)
  const [create, result] = useCreateWorkflowMutation()
  const steps = [
    {
      title: copy('workflow_goal', { site: site.name || site.url || '' }),
      shortTitle: copy('strategy_step_goal'),
      fields: ['name', 'goal'],
    },
    { title: copy('workflow_frequency'), shortTitle: copy('workflow_schedule'), fields: [] },
    { title: copy('workflow_sequence'), shortTitle: copy('workflow_steps'), fields: [] },
    { title: copy('strategy_review'), shortTitle: copy('strategy_step_review') },
  ]
  return (
    <div className="strategy-conversation">
      <Wizard
        form={form}
        steps={steps}
        busy={result.isLoading}
        ready={(i) => i !== 0 || Boolean(values.goal.trim() && values.name.trim())}
        finish={copy('workflow_create')}
        onFinish={async (body) => {
          try {
            key.current ||= crypto.randomUUID()
            const created = await create({
              site: site.id,
              key: key.current,
              body: {
                ...body,
                name: body.name.trim(),
                goal: body.goal.trim(),
                interval_days: Number(body.interval_days),
                item_count: Number(body.item_count),
                start_at: body.start_at ? new Date(body.start_at).toISOString() : null,
              },
            }).unwrap()
            onCreated(created.id)
          } catch {
            /* show API error */
          }
        }}
        footer={result.isError && <p role="alert">{workflowError(result.error, copy)}</p>}
      >
        {(i) =>
          i === 0 ? (
            <div className="stack strategy-goal-step">
              <p>{copy('workflow_explanation')}</p>
              <label>
                {copy('workflow_name')}
                <input maxLength={160} {...form.register('name', { required: true })} />
              </label>
              <div className="strategy-goal-options">
                {['workflow_example_weekly', 'workflow_example_launch'].map((key) => (
                  <button
                    key={key}
                    type="button"
                    className="seo-choice strategy-goal-choice"
                    onClick={() => form.setValue('goal', copy(key), { shouldValidate: true })}
                  >
                    <MaterialSymbol name="auto_awesome" />
                    <strong>{copy(key)}</strong>
                  </button>
                ))}
              </div>
              <textarea
                className="strategy-goal-input"
                rows={6}
                maxLength={1000}
                aria-label={copy('workflow_goal_input')}
                placeholder={copy('strategy_goal_placeholder')}
                {...form.register('goal', { required: true })}
              />
              <label>
                {copy('strategy_audience')}
                <input maxLength={1000} {...form.register('audience')} />
              </label>
            </div>
          ) : i === 1 ? (
            <div className="stack">
              <div className="seo-choice-grid">
                {[0, 1, 7, 30].map((n) => (
                  <button
                    key={n}
                    type="button"
                    className="seo-choice"
                    aria-pressed={Number(values.interval_days) === n}
                    onClick={() => form.setValue('interval_days', n)}
                  >
                    <MaterialSymbol name="calendar_month" />
                    <strong>{copy('workflow_every_' + n)}</strong>
                  </button>
                ))}
              </div>
              <label>
                {copy('workflow_start')}
                <input type="datetime-local" {...form.register('start_at')} />
              </label>
              <p className="muted">{copy('workflow_schedule_help')}</p>
            </div>
          ) : i === 2 ? (
            <div className="stack">
              <label className="check">
                <input type="checkbox" {...form.register('run_audit')} />
                {copy('workflow_run_audit')}
              </label>
              {values.run_audit && (
                <>
                  <label>
                    {copy('seo_audit_collection')}
                    <select {...form.register('collection')}>
                      <option value="pages">{copy('seo_audit_pages')}</option>
                      <option value="posts">{copy('seo_audit_posts')}</option>
                    </select>
                  </label>
                  <label>
                    {copy('seo_audit_keyword')}
                    <input maxLength={180} {...form.register('keyword')} />
                  </label>
                </>
              )}
              <label className="check">
                <input type="checkbox" {...form.register('run_growth')} />
                {copy('workflow_run_growth')}
              </label>
              {values.run_growth && (
                <>
                  <p className="muted">{copy('workflow_growth_help')}</p>
                  <label>
                    {copy('growth_csv_source')}
                    <select {...form.register('growth_source')}>
                      <option value="csv">{copy('growth_csv_latest')}</option>
                      <option value="google">{copy('growth_optional_google')}</option>
                    </select>
                  </label>
                </>
              )}
              <ol className="stack">
                {values.run_audit && <li>{copy('seo_agent')}</li>}
                {values.run_growth && <li>{copy('growth_agent')}</li>}
                <li>{copy('strategy_agent')}</li>
                <li>{copy('workflow_review_proposals')}</li>
                <li>{copy('content_agent')}</li>
              </ol>
              <label>
                {copy('strategy_count')}
                <select {...form.register('item_count')}>
                  {[3, 5, 8, 12].map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {copy('workflow_policy_question')}
                <select {...form.register('approval_policy')}>
                  <option value="review">{copy('workflow_policy_review')}</option>
                  <option value="drafts">{copy('workflow_policy_drafts')}</option>
                </select>
              </label>
              <p>
                {copy(
                  values.approval_policy === 'drafts'
                    ? 'workflow_policy_drafts_help'
                    : 'workflow_review_help',
                )}
              </p>
            </div>
          ) : (
            <WizardReview
              entries={[
                [copy('workflow_name'), values.name],
                [copy('strategy_goal'), values.goal],
                [copy('workflow_schedule'), copy('workflow_every_' + values.interval_days)],
                [copy('workflow_start'), values.start_at || copy('workflow_now')],
                [
                  copy('workflow_steps'),
                  values.run_audit ? copy('workflow_all_agents') : copy('workflow_strategy_only'),
                ],
                [copy('strategy_count'), values.item_count],
                [copy('growth_agent'), values.run_growth ? copy('workflow_growth_enabled') : '—'],
                [
                  copy('workflow_policy_question'),
                  copy('workflow_policy_' + values.approval_policy),
                ],
                [
                  copy('workflow_review_proposals'),
                  copy(
                    values.approval_policy === 'drafts'
                      ? 'workflow_policy_drafts_help'
                      : 'workflow_review_help',
                  ),
                ],
              ]}
            />
          )
        }
      </Wizard>
    </div>
  )
}

function WorkflowReview({ workflowId, run, site, canReview }) {
  const copy = useCopy()
  const detail = useGetStrategyQuery(run.strategy_id, { skip: !run.strategy_id })
  const [selected, setSelected] = useState([])
  const [approve, result] = useApproveWorkflowMutation()
  if (detail.isError) return <QueryFailure query={detail} />
  if (!detail.currentData || detail.currentData.website_id !== site.id)
    return <p>{copy('strategy_loading')}</p>
  const data = detail.currentData
  const allowed = selected.filter((id) =>
    data.items.some((item) => item.id === id && !item.task_id),
  )
  async function submit(itemIds) {
    try {
      await approve({ id: workflowId, runId: run.id, itemIds }).unwrap()
      setSelected([])
    } catch {
      /* show error */
    }
  }
  return (
    <div className="stack">
      <p>{data.summary}</p>
      {data.items.map((item) => (
        <div key={item.id} className="card stack">
          <strong>{item.title}</strong>
          <p>{item.objective}</p>
          <p>{item.rationale}</p>
          <details>
            <summary>{copy('strategy_brief')}</summary>
            <p>{item.brief}</p>
          </details>
          {item.task_id ? (
            <TaskLink id={item.task_id} />
          ) : (
            canReview && (
              <label className="check">
                <input
                  type="checkbox"
                  checked={allowed.includes(item.id)}
                  onChange={(e) =>
                    setSelected((prev) =>
                      e.target.checked ? [...prev, item.id] : prev.filter((id) => id !== item.id),
                    )
                  }
                />
                {copy('strategy_select')}
              </label>
            )
          )}
        </div>
      ))}
      {canReview && (
        <div className="split">
          <Button disabled={!allowed.length || result.isLoading} onClick={() => submit(allowed)}>
            {copy('strategy_approve')}
          </Button>
          <Button variant="secondary" disabled={result.isLoading} onClick={() => submit([])}>
            {copy('workflow_skip')}
          </Button>
        </div>
      )}
      {result.isError && <p role="alert">{workflowError(result.error, copy)}</p>}
    </div>
  )
}

function WorkflowRuns({ id, site, canReview, onRecommend }) {
  const copy = useCopy()
  const [page, setPage] = useState(1)
  const runs = useGetWorkflowRunsQuery({ id, page }, { pollingInterval: 3000 })
  return (
    <section className="stack">
      <h2>{copy('workflow_runs')}</h2>
      {runs.isError && <QueryFailure query={runs} />}
      {!runs.isError && !runs.isLoading && !runs.currentData?.items?.length && (
        <p>{copy('workflow_pending')}</p>
      )}
      {(runs.currentData?.items || []).map((run) => (
        <article className="card stack" key={run.id}>
          <div className="split">
            <strong>{copy('workflow_state_' + run.state)}</strong>
            <span>{new Date(run.scheduled_for).toLocaleString()}</span>
          </div>
          <WorkflowRunReport run={run} onRecommend={canReview ? onRecommend : undefined} />
          {run.error && <p role="alert">{run.error}</p>}
          {run.readiness_task_id && (
            <p>
              {copy('arco_diagnostic_readiness')} · <TaskLink id={run.readiness_task_id} /> ·{' '}
              {run.task_states[run.readiness_task_id]}
            </p>
          )}
          {run.posts_audit_task_id && (
            <p>
              {copy('seo_audit_posts')} · <TaskLink id={run.posts_audit_task_id} /> ·{' '}
              {run.task_states[run.posts_audit_task_id]}
            </p>
          )}
          {run.audit_task_id && (
            <p>
              {copy('seo_agent')} · <TaskLink id={run.audit_task_id} /> ·{' '}
              {run.task_states[run.audit_task_id]}
            </p>
          )}
          {run.growth_task_id && (
            <p>
              {copy('growth_agent')} · <TaskLink id={run.growth_task_id} /> ·{' '}
              {run.task_states[run.growth_task_id]}
            </p>
          )}
          {run.strategy_task_id && (
            <p>
              {copy('strategy_agent')} · <TaskLink id={run.strategy_task_id} /> ·{' '}
              {run.task_states[run.strategy_task_id]}
            </p>
          )}
          {run.state === 'review' && (
            <WorkflowReview workflowId={id} run={run} site={site} canReview={canReview} />
          )}
          {run.content_task_ids.map((task) => (
            <p key={task}>
              {copy('content_agent')} · <TaskLink id={task} /> · {run.task_states[task]}
            </p>
          ))}
        </article>
      ))}
      <div className="split">
        <Button variant="secondary" disabled={page === 1} onClick={() => setPage((v) => v - 1)}>
          {copy('seo_audit_previous')}
        </Button>
        <Button
          variant="secondary"
          disabled={page * 20 >= (runs.currentData?.total || 0)}
          onClick={() => setPage((v) => v + 1)}
        >
          {copy('seo_audit_next')}
        </Button>
      </div>
    </section>
  )
}

function PolicyEditor({ workflow, patch, busy }) {
  const copy = useCopy()
  const current = workflow.configuration.approval_policy || 'review'
  const [policy, setPolicy] = useState(current)
  return (
    <details>
      <summary>{copy('workflow_policy_change')}</summary>
      <div className="stack">
        <label>
          {copy('workflow_policy_question')}
          <select value={policy} onChange={(e) => setPolicy(e.target.value)}>
            <option value="review">{copy('workflow_policy_review')}</option>
            <option value="drafts">{copy('workflow_policy_drafts')}</option>
          </select>
        </label>
        <p>
          {copy(
            policy === 'drafts' ? 'workflow_policy_drafts_help' : 'workflow_policy_review_help',
          )}
        </p>
        <Button
          type="button"
          disabled={busy || policy === current}
          onClick={() => patch({ id: workflow.id, approvalPolicy: policy })}
        >
          {copy('workflow_policy_save')}
        </Button>
      </div>
    </details>
  )
}

function WorkflowWorkspace({ site }) {
  const copy = useCopy()
  const { can } = usePermissions()
  const [creating, setCreating] = useState(false)
  const [suggesting, setSuggesting] = useState(false)
  const [selected, setSelected] = useState('')
  const [page, setPage] = useState(1)
  const list = useGetWorkflowsQuery({ website_id: site.id, page }, { pollingInterval: 5000 })
  const [patch, result] = usePatchWorkflowMutation()
  const manager = can('reviewTasks')
  // A dashboard link lands on the recommendations section after the diagnostic report.
  useEffect(() => {
    if (manager && window.location.hash === '#arco-suggestions') {
      // Defer this navigation-triggered state change outside the effect's render pass.
      const id = setTimeout(() => setSuggesting(true), 0)
      return () => clearTimeout(id)
    }
  }, [manager])
  return (
    <div className="stack">
      <ArcoSitePreparation key={site.id} site={site} />
      <div className="split">
        <p>{copy('workflow_explanation')}</p>
        {manager && (
          <div className="actions">
            <Button
              type="button"
              variant="secondary"
              onClick={() => {
                setCreating(false)
                setSuggesting((v) => !v)
              }}
            >
              {copy('arco_suggestions')}
            </Button>
            <Button
              type="button"
              onClick={() => {
                setSuggesting(false)
                setCreating((v) => !v)
              }}
            >
              {copy('workflow_new')}
            </Button>
          </div>
        )}
      </div>
      {suggesting && manager && (
        <ArcoSuggestions
          site={site}
          onClose={() => setSuggesting(false)}
          onCreated={(id) => {
            setSelected(id)
            setSuggesting(false)
            setPage(1)
          }}
        />
      )}
      {creating && manager && (
        <WorkflowWizard
          site={site}
          onCreated={(id) => {
            setSelected(id)
            setCreating(false)
            setPage(1)
          }}
        />
      )}
      {list.isError && <QueryFailure query={list} />}
      {(list.currentData?.items || []).map((workflow) => (
        <section key={workflow.id} className="card stack">
          <div className="split">
            <Button
              variant="secondary"
              onClick={() => setSelected((v) => (v === workflow.id ? '' : workflow.id))}
            >
              {workflow.name}
            </Button>
            <span>
              {copy('workflow_every_' + workflow.interval_days)} ·{' '}
              {workflow.active ? copy('workflow_active') : copy('workflow_inactive')}
            </span>
          </div>
          <p>{workflow.configuration.goal}</p>
          <div className="split">
            <span>
              {copy('workflow_policy_' + (workflow.configuration.approval_policy || 'review'))}
            </span>
            {manager && <PolicyEditor workflow={workflow} patch={patch} busy={result.isLoading} />}
          </div>
          {workflow.next_run_at && (
            <p>
              {copy('workflow_next')}: {new Date(workflow.next_run_at).toLocaleString()}
            </p>
          )}
          {manager && (workflow.active || workflow.interval_days > 0) && (
            <Button
              variant="secondary"
              disabled={result.isLoading}
              onClick={() => patch({ id: workflow.id, active: !workflow.active })}
            >
              {copy(workflow.active ? 'workflow_pause' : 'workflow_resume')}
            </Button>
          )}
          {selected === workflow.id && (
            <WorkflowRuns
              key={workflow.id}
              id={workflow.id}
              site={site}
              canReview={manager}
              onRecommend={() => {
                setCreating(false)
                setSuggesting(true)
              }}
            />
          )}
        </section>
      ))}
      {!list.isError && !list.isLoading && !list.currentData?.items?.length && !creating && (
        <p>{copy('workflow_empty')}</p>
      )}
      {list.currentData?.total > 20 && (
        <div className="split">
          <Button variant="secondary" disabled={page === 1} onClick={() => setPage((v) => v - 1)}>
            {copy('seo_audit_previous')}
          </Button>
          <Button
            variant="secondary"
            disabled={page * 20 >= list.currentData.total}
            onClick={() => setPage((v) => v + 1)}
          >
            {copy('seo_audit_next')}
          </Button>
        </div>
      )}
      {result.isError && <p role="alert">{workflowError(result.error, copy)}</p>}
    </div>
  )
}

export default function WorkflowPage() {
  const copy = useCopy()
  const { activeSite } = useWebsiteContext()
  return (
    <>
      <AgentHeading agent="workflowAgent" title={copy('workflow_agent')} />
      {activeSite ? (
        <WorkflowErrorBoundary
          key={activeSite.id}
          title={copy('workflow_runtime_title')}
          message={copy('workflow_runtime_message')}
          reload={copy('workflow_reload')}
        >
          <WorkflowWorkspace site={activeSite} />
        </WorkflowErrorBoundary>
      ) : (
        <Link href={routes.websites}>{copy('seo_wizard_connect_site')}</Link>
      )}
    </>
  )
}
