'use client'

import Link from 'next/link'
import { useState, useRef } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { AgentHeading } from '@/components/agents/AgentCharacter'
import { useCopy } from '@/i18n/useCopy'
import { useWebsiteContext } from '@/hooks/useWebsiteContext'
import { usePermissions } from '@/hooks/usePermissions'
import { TaskLink } from '@/components/common'
import { Button } from '@/components/ui/Button'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { Wizard, WizardReview } from '@/components/wizard/Wizard'
import { routes } from '@/constants/routes'
import { useGetTasksQuery, useGetTaskQuery } from '@/api/taskApi'
import {
  useGetStrategiesQuery,
  useGetStrategyQuery,
  useStartStrategyMutation,
  useApproveStrategyMutation,
} from '@/api/strategyApi'

function StrategyWizard({ site, audits, onStarted }) {
  const copy = useCopy()
  const form = useForm({
    defaultValues: { audit_task_id: '', goal: '', audience: '', timeframe_days: 30, item_count: 5 },
  })
  const values = useWatch({ control: form.control })
  const [start, result] = useStartStrategyMutation()
  const key = useRef(null)
  const steps = [
    {
      title: copy('strategy_goal_for_site', { site: site.name || site.url || '' }),
      shortTitle: copy('strategy_step_goal'),
      description: copy('strategy_goal_help'),
      fields: ['goal', 'audience'],
    },
    {
      title: copy('strategy_source'),
      shortTitle: copy('strategy_step_source'),
      fields: ['audit_task_id'],
    },
    {
      title: copy('strategy_scope'),
      shortTitle: copy('strategy_step_scope'),
      fields: ['timeframe_days', 'item_count'],
    },
    { title: copy('strategy_review'), shortTitle: copy('strategy_step_review') },
  ]
  async function submit(body) {
    key.current ||= crypto.randomUUID()
    try {
      const task = await start({
        site: site.id,
        body: {
          ...body,
          goal: body.goal.trim(),
          audit_task_id: body.audit_task_id || null,
          timeframe_days: Number(body.timeframe_days),
          item_count: Number(body.item_count),
        },
        key: key.current,
      }).unwrap()
      onStarted(task.id)
    } catch {
      /* render server error below */
    }
  }
  return (
    <div className="strategy-conversation">
      <Wizard
        form={form}
        steps={steps}
        onFinish={submit}
        busy={result.isLoading}
        finish={copy('strategy_create')}
        ready={(index) => index !== 0 || Boolean(values.goal.trim())}
        footer={
          result.isError && (
            <p role="alert">{result.error?.data?.error?.message || copy('strategy_error')}</p>
          )
        }
      >
        {(index) =>
          index === 1 ? (
            <div className="stack">
              {audits.isLoading && <p>{copy('strategy_loading')}</p>}
              {audits.isError && <p role="alert">{copy('strategy_error')}</p>}
              <label>
                {copy('strategy_choose_report')}
                <select {...form.register('audit_task_id')}>
                  <option value="">{copy('strategy_auto_report')}</option>
                  {(audits.currentData?.items || []).map((audit) => (
                    <option key={audit.id} value={audit.id}>
                      {new Date(audit.created_at).toLocaleString()} · {audit.id.slice(0, 8)}
                    </option>
                  ))}
                </select>
              </label>
              {!audits.isLoading && !audits.isError && !audits.currentData?.items?.length && (
                <p>{copy('strategy_no_reports')}</p>
              )}
              <p className="muted">{copy('strategy_source_limit')}</p>
            </div>
          ) : index === 0 ? (
            <div className="strategy-goal-step stack">
              <div className="strategy-goal-options" aria-label={copy('strategy_goal_examples')}>
                {[
                  ['launch', 'language'],
                  ['leads', 'trending_up'],
                  ['authority', 'auto_stories'],
                ].map(([kind, icon]) => (
                  <button
                    key={kind}
                    type="button"
                    className="seo-choice strategy-goal-choice"
                    aria-pressed={values.goal === copy('strategy_goal_' + kind)}
                    onClick={() =>
                      form.setValue('goal', copy('strategy_goal_' + kind), {
                        shouldValidate: true,
                        shouldDirty: true,
                      })
                    }
                  >
                    <MaterialSymbol name={icon} size={26} />
                    <strong>{copy('strategy_goal_' + kind)}</strong>
                  </button>
                ))}
              </div>
              <textarea
                className="strategy-goal-input"
                aria-label={copy('strategy_goal')}
                placeholder={copy('strategy_goal_placeholder')}
                rows={6}
                dir="auto"
                maxLength={1000}
                {...form.register('goal', { required: true, maxLength: 1000 })}
              />
              <label className="strategy-audience-field">
                {copy('strategy_audience')}
                <input
                  placeholder={copy('strategy_audience_placeholder')}
                  dir="auto"
                  maxLength={1000}
                  {...form.register('audience')}
                />
              </label>
            </div>
          ) : index === 2 ? (
            <div className="stack">
              <label>
                {copy('strategy_days')}
                <select {...form.register('timeframe_days', { valueAsNumber: true })}>
                  {[7, 30, 60, 90, 180].map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {copy('strategy_count')}
                <select {...form.register('item_count', { valueAsNumber: true })}>
                  {[3, 5, 8, 12].map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          ) : (
            <WizardReview
              entries={[
                [copy('strategy_goal'), values.goal],
                [
                  copy('strategy_choose_report'),
                  values.audit_task_id || copy('strategy_auto_report'),
                ],
                [copy('strategy_audience'), values.audience],
                [copy('strategy_days'), values.timeframe_days],
                [copy('strategy_count'), values.item_count],
              ]}
            />
          )
        }
      </Wizard>
    </div>
  )
}

function StrategyDetail({ id, site }) {
  const copy = useCopy()
  const { can } = usePermissions()
  const detail = useGetStrategyQuery(id)
  const [selected, setSelected] = useState([])
  const [approve, result] = useApproveStrategyMutation()
  const data = detail.currentData
  if (detail.isError) return <p role="alert">{copy('strategy_error')}</p>
  if (!data || data.website_id !== site.id) return <p>{copy('strategy_loading')}</p>
  const available = selected.filter((itemId) =>
    data.items.some((item) => item.id === itemId && !item.task_id),
  )
  return (
    <section className="card stack">
      <h2>{data.goal}</h2>
      <p dir="auto">{data.summary}</p>
      {data.growth_report_id && (
        <p className="muted">
          <Link className="text-link" href={routes.growth}>
            {copy('growth_agent')}
          </Link>{' '}
          · {copy('growth_basis')} #{data.growth_report_id.slice(0, 8)}
        </p>
      )}
      <p className="muted">
        {copy('strategy_evidence')} · {data.source_report_ids.length} ·{' '}
        {data.audit_task_id && <TaskLink id={data.audit_task_id} />}
      </p>
      {data.readiness && (
        <details open className="card stack">
          <summary>
            {copy('strategy_readiness')} · {copy('strategy_stage_' + data.readiness.stage)}
          </summary>
          <p>{data.readiness.summary}</p>
          <p className="muted">
            {copy('strategy_pages')} · {data.readiness.inventory.pages.total} /{' '}
            {copy('strategy_posts')} · {data.readiness.inventory.posts.total}
          </p>
          {Object.values(data.readiness.inventory).some((entry) => !entry.complete) && (
            <p className="muted">{copy('strategy_partial_inventory')}</p>
          )}
          {data.readiness.findings.map((item, index) => (
            <div key={index} className="stack">
              <strong>
                {item.role} · {copy('strategy_status_' + item.status)}
              </strong>
              <p>{item.reason}</p>
            </div>
          ))}
        </details>
      )}
      {data.items.map((item) => (
        <article className="card stack" key={item.id}>
          <div className="split">
            <strong>{item.title}</strong>
            <span>{copy('strategy_priority_' + item.priority)}</span>
          </div>
          <p>
            {copy('strategy_keyword')}: {item.keyword}
          </p>
          <p>
            {item.target_remote_id
              ? copy('strategy_revision')
              : item.content_type === 'article'
                ? copy('strategy_article')
                : copy('strategy_page')}
          </p>
          <p>{item.objective}</p>
          <p>{item.rationale}</p>
          <details>
            <summary>{copy('strategy_brief')}</summary>
            <p className="preserve">{item.brief}</p>
          </details>
          <p className="muted small">
            {copy('strategy_evidence')}: {item.source_report_ids.length}
          </p>
          {item.task_id ? (
            <TaskLink id={item.task_id} />
          ) : (
            can('reviewTasks') && (
              <label className="check">
                <input
                  type="checkbox"
                  checked={available.includes(item.id)}
                  onChange={(e) =>
                    setSelected((prev) =>
                      e.target.checked ? [...prev, item.id] : prev.filter((v) => v !== item.id),
                    )
                  }
                />
                {copy('strategy_select')}
              </label>
            )
          )}
        </article>
      ))}
      {can('reviewTasks') && (
        <Button
          disabled={!available.length || result.isLoading}
          onClick={async () => {
            try {
              await approve({ id, itemIds: available }).unwrap()
              setSelected([])
            } catch {
              /* render server error below */
            }
          }}
        >
          {copy('strategy_approve')}
        </Button>
      )}
      {result.isError && (
        <p role="alert">{result.error?.data?.error?.message || copy('strategy_error')}</p>
      )}
    </section>
  )
}

function StrategyWorkspace({ site }) {
  const copy = useCopy()
  const { can } = usePermissions()
  const [taskId, setTaskId] = useState('')
  const [historyId, setHistoryId] = useState('')
  const [page, setPage] = useState(1)
  const [showHistory, setShowHistory] = useState(false)
  const [version, setVersion] = useState(0)
  const audits = useGetTasksQuery({
    website_id: site.id,
    action: 'seo_audit',
    state: 'completed',
    limit: 100,
  })
  const history = useGetStrategiesQuery({ website_id: site.id, page }, { pollingInterval: 5000 })
  const task = useGetTaskQuery(taskId, { skip: !taskId, pollingInterval: 2000 })
  const currentId =
    task.currentData?.state === 'completed' ? task.currentData.result?.strategy_id : ''
  const selected = historyId || currentId
  return (
    <div className="stack">
      <div className="split">
        <Button variant="secondary" onClick={() => setShowHistory((v) => !v)}>
          {copy('strategy_history')}
        </Button>
        {!!taskId && (
          <Button
            variant="secondary"
            onClick={() => {
              setTaskId('')
              setHistoryId('')
              setVersion((v) => v + 1)
            }}
          >
            {copy('strategy_new')}
          </Button>
        )}
      </div>
      {showHistory && (
        <section className="card stack">
          <h2>{copy('strategy_history')}</h2>
          {history.isError && <p role="alert">{copy('strategy_error')}</p>}
          {(history.currentData?.items || []).map((item) => (
            <Button key={item.id} variant="secondary" onClick={() => setHistoryId(item.id)}>
              {item.goal} · {new Date(item.created_at).toLocaleDateString()}
            </Button>
          ))}
          {!history.currentData?.items?.length && <p>{copy('strategy_empty')}</p>}
          <div className="split">
            <Button variant="secondary" disabled={page === 1} onClick={() => setPage((v) => v - 1)}>
              {copy('seo_audit_previous')}
            </Button>
            <Button
              variant="secondary"
              disabled={page * 20 >= (history.currentData?.total || 0)}
              onClick={() => setPage((v) => v + 1)}
            >
              {copy('seo_audit_next')}
            </Button>
          </div>
        </section>
      )}
      {!taskId && can('editContent') && (
        <StrategyWizard
          key={version}
          site={site}
          audits={audits}
          onStarted={(id) => {
            setTaskId(id)
            setHistoryId('')
          }}
        />
      )}
      {taskId && (
        <div className="card">
          <TaskLink id={taskId} /> · {task.currentData?.state || copy('strategy_loading')}{' '}
          {task.currentData?.error || ''}
        </div>
      )}
      {selected && <StrategyDetail key={selected} id={selected} site={site} />}
    </div>
  )
}

export default function StrategyPage() {
  const copy = useCopy()
  const { activeSite } = useWebsiteContext()
  return (
    <>
      <AgentHeading agent="strategyAgent" title={copy('strategy_agent')} />
      {activeSite ? (
        <StrategyWorkspace key={activeSite.id} site={activeSite} />
      ) : (
        <Link href={routes.websites}>{copy('seo_wizard_connect_site')}</Link>
      )}
    </>
  )
}
