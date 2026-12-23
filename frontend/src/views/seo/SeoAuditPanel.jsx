'use client'

import { useState } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { z } from 'zod'
import { zodResolver } from '@hookform/resolvers/zod'
import { useCopy } from '@/i18n/useCopy'
import { agentApi, useGetAgentsQuery } from '@/api/agentApi'
import { taskApi, useGetTaskQuery, useGetTasksQuery, useGetSeoReportsQuery } from '@/api/taskApi'
import { useGetWebsiteCollectionQuery, websiteApi } from '@/api/websiteApi'
import { Feedback, TaskLink } from '@/components/common'
import { Button } from '@/components/ui/Button'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { usePermissions } from '@/hooks/usePermissions'

const schema = z.object({
  agent_id: z.string().min(1),
  collection: z.enum(['pages', 'posts']),
  remote_id: z.string().optional(),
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
  const seoAgents = (agents?.items || []).filter((agent) => agent.enabled && agent.kind === 'seo')
  const contentAgents = (agents?.items || []).filter(
    (agent) => agent.enabled && agent.kind !== 'seo',
  )
  const mutate = useMutationDispatcher()
  const action = useAction()
  const [taskId, setTaskId] = useState('')
  const [compareId, setCompareId] = useState('')
  const [reportPage, setReportPage] = useState(1)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const {
    register,
    handleSubmit,
    control,
    setValue,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      agent_id: '',
      collection: 'pages',
      remote_id: '',
      keyword: '',
      criteria: (site.seo_criteria || []).join('\n'),
    },
  })
  const collection = useWatch({ control, name: 'collection' })
  const remoteId = useWatch({ control, name: 'remote_id' })
  const items = useGetWebsiteCollectionQuery({ id: site.id, collection, page, search, limit: 20 })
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

  async function createAgent() {
    const agent = await action.run(
      () =>
        mutate(agentApi.endpoints.createAgent, {
          name: copy('seo_agent'),
          kind: 'seo',
          enabled: true,
          instructions:
            'Analyze SEO only; report evidence and actionable suggestions. Never modify website content.',
          allowed_tools: ['audit_website_seo'],
        }),
      copy('agent_saved'),
    )
    if (agent?.id) setValue('agent_id', agent.id)
  }

  return (
    <section className="card stack">
      <h2>{copy('seo_audit')}</h2>
      <p>{copy('seo_audit_description')}</p>
      {can('manager') && !seoAgents.length && (
        <div>
          <Button type="button" disabled={action.busy} onClick={createAgent}>
            {copy('create_seo_agent')}
          </Button>
        </div>
      )}
      {can('editor') && (
        <form
          className="stack"
          onSubmit={handleSubmit(async (values) => {
            const result = await action.run(async () => {
              const criteria = values.criteria
                .split('\n')
                .map((line) => line.trim())
                .filter(Boolean)
              if (JSON.stringify(criteria) !== JSON.stringify(site.seo_criteria || [])) {
                await mutate(websiteApi.endpoints.updateSeoCriteria, {
                  id: site.id,
                  body: { custom_criteria: criteria },
                })
              }
              return mutate(taskApi.endpoints.enqueueTask, {
                key: crypto.randomUUID(),
                body: {
                  action: 'seo_audit',
                  website_id: site.id,
                  agent_id: values.agent_id,
                  parameters: {
                    collection: values.collection,
                    remote_id: values.remote_id ? Number(values.remote_id) : null,
                    keyword: values.keyword.trim(),
                    custom_criteria: criteria,
                  },
                },
              })
            }, copy('seo_audit_queued'))
            if (result?.id) {
              setTaskId(result.id)
              setReportPage(1)
              setCompareId('')
            }
          })}
        >
          <label>
            {copy('seo_agent')}
            <select required {...register('agent_id')}>
              <option value="">{copy('select_agent')}</option>
              {seoAgents.map((agent) => (
                <option key={agent.id} value={agent.id}>
                  {agent.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            {copy('seo_audit_collection')}
            <select
              {...register('collection', {
                onChange: () => {
                  setValue('remote_id', '')
                  setPage(1)
                  setSearch('')
                },
              })}
            >
              <option value="pages">{copy('seo_audit_pages')}</option>
              <option value="posts">{copy('seo_audit_posts')}</option>
            </select>
          </label>
          <label>
            {copy('seo_audit_search')}
            <input
              value={search}
              onChange={(event) => {
                setSearch(event.target.value)
                setPage(1)
              }}
            />
          </label>
          <label>
            {copy('seo_audit_target')}
            <select {...register('remote_id')}>
              <option value="">{copy('seo_audit_all')}</option>
              {remoteId &&
                !(items.currentData?.items || []).some((row) => String(row.id) === remoteId) && (
                  <option value={remoteId}>#{remoteId}</option>
                )}
              {(items.currentData?.items || []).map((row) => (
                <option key={row.id} value={String(row.id)}>
                  {row.title?.rendered || row.title?.raw || row.id}
                </option>
              ))}
            </select>
          </label>
          {items.isError && <p role="alert">{copy('seo_audit_page_error')}</p>}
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
          <label>
            {copy('seo_audit_keyword')}
            <input maxLength={180} {...register('keyword')} />
          </label>
          <label>
            {copy('seo_audit_criteria')}
            <textarea rows={4} maxLength={3100} {...register('criteria')} />
          </label>
          {errors.criteria && <p role="alert">{copy('seo_audit_criteria_error')}</p>}
          <details>
            <summary>{copy('seo_audit_default_checks')}</summary>
            <ul>
              {checks.map((id) => (
                <li key={id}>{copy('seo_criterion_' + id)}</li>
              ))}
            </ul>
          </details>
          <div>
            <Button disabled={action.busy || !seoAgents.length}>{copy('seo_audit_run')}</Button>
          </div>
        </form>
      )}
      <Feedback action={action} />
      <label>
        {copy('seo_audit_history')}
        <select
          value={taskId}
          onChange={(event) => {
            setTaskId(event.target.value)
            setReportPage(1)
            setCompareId('')
          }}
        >
          <option value="">{copy('seo_audit_select')}</option>
          {taskId && !audits.some(({ id }) => id === taskId) && (
            <option value={taskId}>{taskId.slice(0, 8)}</option>
          )}
          {audits.map((audit) => (
            <option key={audit.id} value={audit.id}>
              {new Date(audit.created_at).toLocaleString()} · {audit.state}
            </option>
          ))}
        </select>
      </label>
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
              onClick={() => setValue('criteria', report.custom_criteria.join('\n'))}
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
      {result.findings.map((row) => (
        <div key={row.id} className="stack">
          <strong>
            {row.status === 'pass' ? '✅' : row.status === 'fail' ? '❌' : '⚪'}{' '}
            {checks.includes(row.id) ? copy('seo_criterion_' + row.id) : row.label}
          </strong>
          {previous?.findings.some((old) => old.id === row.id && old.label === row.label) && (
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
