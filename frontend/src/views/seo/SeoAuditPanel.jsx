'use client'

import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { zodResolver } from '@hookform/resolvers/zod'
import { useCopy } from '@/i18n/useCopy'
import { useGetAgentsQuery } from '@/api/agentApi'
import { taskApi, useGetTaskQuery, useGetTasksQuery, useGetSeoReportsQuery } from '@/api/taskApi'
import { websiteApi } from '@/api/websiteApi'
import { Feedback, TaskLink } from '@/components/common'
import { Button } from '@/components/ui/Button'
import {
  Dialog,
  DialogTrigger,
  DialogContent,
  DialogTitle,
  DialogDescription,
  DialogClose,
} from '@/components/ui/Dialog'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { usePermissions } from '@/hooks/usePermissions'
import { SeoAuditWizard } from './SeoAuditWizard'

const schema = z.object({
  collection: z.enum(['pages', 'posts']),
  remote_ids: z.array(z.number().int().positive()).max(1000),
  keyword: z.string().max(180),
  criteria: z
    .string()
    .max(3100)
    .refine((value) => {
      const lines = value
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean)
      return (
        lines.length <= 10 &&
        lines.every((line) => line.length <= 300) &&
        new Set(lines).size === lines.length
      )
    }),
})

const checks = [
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

export function SeoAuditPanel({ site }) {
  const copy = useCopy()
  const { can } = usePermissions()
  const { currentData: agents } = useGetAgentsQuery()
  const contentAgents = (agents?.items || []).filter(
    (agent) => agent.enabled && agent.kind !== 'seo',
  )
  const mutate = useMutationDispatcher()
  const action = useAction()
  const [taskId, setTaskId] = useState('')
  const [currentRunId, setCurrentRunId] = useState('')
  const [historyOpen, setHistoryOpen] = useState(false)
  const [compareId, setCompareId] = useState('')
  const [reportPage, setReportPage] = useState(1)
  const [wizardVersion, setWizardVersion] = useState(0)
  const [started, setStarted] = useState(false)
  const [savedCriteria, setSavedCriteria] = useState(site.seo_criteria || [])
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      collection: 'pages',
      remote_ids: [],
      keyword: '',
      criteria: savedCriteria.join('\n'),
    },
  })
  const { reset } = form
  const history = useGetTasksQuery(
    { website_id: site.id, limit: 100, action: 'seo_audit' },
    { pollingInterval: 10000 },
  )
  const audits = (history.currentData?.items || []).filter((task) => task.action === 'seo_audit')
  const task = useGetTaskQuery(taskId, { skip: !taskId, pollingInterval: 2500 })
  const report =
    task.currentData?.website_id === site.id ? task.currentData?.result?.seo_audit : null

  const compare = useGetTaskQuery(compareId, { skip: !compareId })
  const reports = useGetSeoReportsQuery(
    { id: taskId, page: reportPage, limit: 20 },
    { skip: !report, pollingInterval: task.currentData?.state === 'completed' ? 0 : 2500 },
  )
  const comparison =
    compare.currentData?.website_id === site.id ? compare.currentData?.result?.seo_audit : null

  const visibleIds = (reports.currentData?.items || []).map((row) => row.remote_id).join(',')
  const previousReports = useGetSeoReportsQuery(
    { id: compareId, remote_ids: visibleIds, limit: 100 },
    { skip: !comparison || !visibleIds },
  )

  function selectTask(id) {
    setTaskId(id)
    setReportPage(1)
    setCompareId('')
  }
  function openHistory(open) {
    setHistoryOpen(open)
    selectTask(open ? '' : currentRunId)
  }

  const resultView = (
    <div className="stack">
      {taskId && task.currentData && (
        <p>
          <TaskLink id={taskId} /> · {task.currentData.state} {task.currentData.error || ''}
        </p>
      )}
      {report && (
        <>
          <p>
            {copy('seo_audit_results')} · {report.total} / {report.expected ?? report.total}
          </p>
          {can('editor') && report.custom_criteria?.length > 0 && (
            <Button
              variant="secondary"
              type="button"
              onClick={() => {
                reset({
                  collection: 'pages',
                  remote_ids: [],
                  keyword: '',
                  criteria: report.custom_criteria.join('\n'),
                })
                setStarted(false)
                if (historyOpen) openHistory(false)
                setWizardVersion((value) => value + 1)
              }}
            >
              {copy('seo_audit_reuse_criteria')}
            </Button>
          )}
          <label>
            {copy('seo_audit_compare')}
            <select value={compareId} onChange={(event) => setCompareId(event.target.value)}>
              <option value="">{copy('seo_audit_select')}</option>
              {audits
                .filter((audit) => audit.id !== taskId && audit.state === 'completed')
                .map((audit) => (
                  <option key={audit.id} value={audit.id}>
                    {new Date(audit.created_at).toLocaleString()}
                  </option>
                ))}
            </select>
          </label>
          {reports.isError && <p role="alert">{copy('seo_audit_report_error')}</p>}
          <div className="split">
            <Button
              type="button"
              variant="secondary"
              disabled={reportPage === 1}
              onClick={() => setReportPage(reportPage - 1)}
            >
              {copy('seo_audit_previous')}
            </Button>
            <span>{reportPage}</span>
            <Button
              type="button"
              variant="secondary"
              disabled={reportPage * 20 >= (reports.currentData?.total || 0)}
              onClick={() => setReportPage(reportPage + 1)}
            >
              {copy('seo_audit_next')}
            </Button>
          </div>
          {(reports.currentData?.items || []).map((result) => (
            <AuditResult
              key={taskId + ':' + result.remote_id}
              taskId={taskId}
              result={result}
              previous={
                comparison?.collection === report.collection && compareId !== taskId
                  ? previousReports.currentData?.items.find(
                      (row) => row.remote_id === result.remote_id,
                    )
                  : undefined
              }
              contentAgents={contentAgents}
              canApprove={can('manager') && task.currentData?.state === 'completed'}
            />
          ))}
        </>
      )}
    </div>
  )

  return (
    <section className="card stack">
      <div className="seo-panel-heading">
        <div>
          <h2>{copy('seo_audit')}</h2>
          <p>{copy('seo_audit_description')}</p>
        </div>
        <Dialog open={historyOpen} onOpenChange={openHistory}>
          <DialogTrigger asChild>
            <Button type="button" variant="secondary" className="seo-history-trigger">
              <MaterialSymbol name="history" size={20} /> {copy('seo_audit_history')}
            </Button>
          </DialogTrigger>
          <DialogContent className="seo-history-panel">
            <div className="split">
              <DialogTitle>{copy('seo_audit_history')}</DialogTitle>
              <DialogClose asChild>
                <Button type="button" variant="icon" aria-label={copy('seo_history_close')}>
                  <MaterialSymbol name="close" size={22} />
                </Button>
              </DialogClose>
            </div>
            <DialogDescription>
              {copy('seo_history_description', { site: site.name || site.url || '' })}
            </DialogDescription>
            {history.isFetching && !audits.length && <p>{copy('seo_wizard_loading')}</p>}
            {history.isError && <p role="alert">{copy('seo_audit_report_error')}</p>}
            {!history.isFetching && !history.isError && !audits.length && (
              <p className="muted">{copy('seo_history_empty')}</p>
            )}
            {audits.length > 0 && (
              <div className="seo-history-list" aria-label={copy('seo_audit_history')}>
                {audits.map((audit) => (
                  <button
                    key={audit.id}
                    type="button"
                    className="seo-target"
                    aria-pressed={taskId === audit.id}
                    onClick={() => selectTask(audit.id)}
                  >
                    <span className="seo-target-details">
                      <bdi>{new Date(audit.created_at).toLocaleString()}</bdi>
                      <span className="muted">{audit.state}</span>
                    </span>
                    <MaterialSymbol name="chevron_right" size={20} className="directional" />
                  </button>
                ))}
              </div>
            )}
            {taskId && resultView}
          </DialogContent>
        </Dialog>
      </div>
      {can('editor') &&
        (started ? (
          <div className="seo-conversation stack" role="status">
            <div className="seo-agent-message">
              <span className="seo-agent-avatar" aria-hidden="true" />
              <p>{copy('seo_wizard_started')}</p>
            </div>
            <Button
              type="button"
              variant="secondary"
              onClick={() => {
                reset({
                  collection: 'pages',
                  remote_ids: [],
                  keyword: '',
                  criteria: savedCriteria.join('\n'),
                })
                setStarted(false)
                setWizardVersion((value) => value + 1)
              }}
            >
              {copy('seo_wizard_new')}
            </Button>
          </div>
        ) : (
          <SeoAuditWizard
            key={wizardVersion}
            form={form}
            site={site}
            busy={action.busy}
            onFinish={async (values) => {
              const criteria = values.criteria
                .split('\n')
                .map((line) => line.trim())
                .filter(Boolean)
              const result = await action.run(async () => {
                if (JSON.stringify(criteria) !== JSON.stringify(savedCriteria)) {
                  await mutate(websiteApi.endpoints.updateSeoCriteria, {
                    id: site.id,
                    body: { custom_criteria: criteria },
                  })
                  setSavedCriteria(criteria)
                }
                return mutate(taskApi.endpoints.enqueueTask, {
                  key: crypto.randomUUID(),
                  body: {
                    action: 'seo_audit',
                    website_id: site.id,
                    parameters: {
                      collection: values.collection,
                      remote_ids: values.remote_ids.length ? values.remote_ids : null,
                      keyword: values.keyword.trim(),
                      custom_criteria: criteria,
                    },
                  },
                })
              }, copy('seo_audit_queued'))
              if (result?.id) {
                setCurrentRunId(result.id)
                selectTask(result.id)
                setStarted(true)
              }
            }}
          />
        ))}
      <Feedback action={action} />
      {!historyOpen && resultView}
    </section>
  )
}

export function AuditResult({ taskId, result, previous, contentAgents, canApprove }) {
  const copy = useCopy()
  const [selected, setSelected] = useState([])
  const [contentAgentId, setContentAgentId] = useState('')
  const [handoffId, setHandoffId] = useState('')
  const mutate = useMutationDispatcher()
  const action = useAction()
  return (
    <details className="card stack">
      <summary dir="auto">
        {result.title || '#' + result.remote_id} · ✅ {result.passed} ❌ {result.failed} ⚪{' '}
        {result.unknown}
      </summary>
      {result.keyword && (
        <p>
          {copy('seo_audit_keyword')}: <bdi>{result.keyword}</bdi>
        </p>
      )}
      {previous && previous.keyword !== result.keyword && (
        <p className="muted">
          {copy('seo_history_different_keyword')} <bdi>{previous.keyword || '—'}</bdi>
        </p>
      )}
      {result.findings.map((row) => (
        <div key={row.id} className="stack">
          <strong>
            {row.status === 'pass' ? '✅' : row.status === 'fail' ? '❌' : '⚪'}{' '}
            {checks.includes(row.id) ? copy('seo_criterion_' + row.id) : row.label}
          </strong>
          {previous?.keyword === result.keyword &&
            previous?.findings.some((old) => old.id === row.id && old.label === row.label) && (
              <p>
                {copy('seo_audit_previous_result')}:{' '}
                {copy(
                  'seo_status_' +
                    previous.findings.find((old) => old.id === row.id && old.label === row.label)
                      .status,
                )}
              </p>
            )}
          <p dir="auto">{row.reason}</p>
          {row.suggestion && <p dir="auto">{row.suggestion}</p>}
          {canApprove && row.status === 'fail' && (
            <label className="check">
              <input
                type="checkbox"
                checked={selected.includes(row.id)}
                onChange={(event) =>
                  setSelected(
                    event.target.checked
                      ? [...selected, row.id]
                      : selected.filter((id) => id !== row.id),
                  )
                }
              />
              {copy('seo_audit_select_fix')}
            </label>
          )}
        </div>
      ))}
      {(result.remediations || []).map((task) => (
        <p key={task.id}>
          <TaskLink id={task.id} /> · {task.state}
        </p>
      ))}
      {canApprove && result.failed > 0 && (
        <div className="stack">
          <label>
            {copy('content_agent')}
            <select
              value={contentAgentId}
              onChange={(event) => setContentAgentId(event.target.value)}
            >
              <option value="">{copy('select_agent')}</option>
              {contentAgents.map((agent) => (
                <option key={agent.id} value={agent.id}>
                  {agent.name}
                </option>
              ))}
            </select>
          </label>
          <Button
            disabled={!selected.length || !contentAgentId || action.busy}
            type="button"
            onClick={async () => {
              const created = await action.run(
                () =>
                  mutate(taskApi.endpoints.seoHandoff, {
                    id: taskId,
                    body: {
                      content_agent_id: contentAgentId,
                      remote_id: result.remote_id,
                      criterion_ids: selected,
                    },
                  }),
                copy('seo_audit_handoff_created'),
              )
              if (created?.id) setHandoffId(created.id)
            }}
          >
            {copy('seo_audit_approve_findings')}
          </Button>
          {handoffId && <TaskLink id={handoffId}>{copy('seo_audit_review_fix')}</TaskLink>}
          <Feedback action={action} />
        </div>
      )}
    </details>
  )
}
