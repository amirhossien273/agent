'use client'

import Link from 'next/link'
import { useState } from 'react'
import { useTranslations } from 'next-intl'
import { ExternalLink, Globe2 } from 'lucide-react'
import { taskApi, useGetTaskQuery, useGetTaskStepsQuery } from '@/api/taskApi'
import { useGetWebsiteQuery } from '@/api/websiteApi'
import { Badge, Feedback, State } from '@/components/common'
import { ApprovalPanel } from '@/components/agents/ApprovalPanel'
import { executionLabel } from '@/components/agents/ExecutionPlan'
import { ContentArtifact } from '@/components/contents/ContentArtifact'
import { ImagePreview } from '@/components/media/ImagePreview'
import { Button } from '@/components/ui/Button'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { useTaskEvents } from '@/hooks/useTaskEvents'
import { usePermissions } from '@/hooks/usePermissions'
import { useAppDispatch } from '@/redux/hooks'
import { useCopy } from '@/i18n/useCopy'
import { TaskProgress } from './TaskProgress'
import { TaskTimeline } from './TaskTimeline'
import { TaskLogs } from './TaskLogs'

export function TaskPanel({ id, compact = false, onRequestChanges }) {
  const copy = useCopy()
  const t = useTranslations('product')
  const query = useGetTaskQuery(id, { pollingInterval: 10000 })
  const steps = useGetTaskStepsQuery(id)
  const websiteId = query.currentData?.website_id
  const website = useGetWebsiteQuery(websiteId, { skip: !websiteId })
  const action = useAction()
  const mutate = useMutationDispatcher()
  const dispatch = useAppDispatch()
  const [editing, setEditing] = useState({})
  const { can } = usePermissions()
  useTaskEvents(id, query.currentData?.state)
  async function transition(name) {
    const result = await action.run(
      () => mutate(taskApi.endpoints.transitionTask, { id, action: name }),
      copy('task_updated'),
    )
    if (result) dispatch(taskApi.util.upsertQueryData('getTask', id, result))
    return Boolean(result)
  }
  async function selectTarget(remoteId) {
    const result = await action.run(() =>
      mutate(taskApi.endpoints.selectWordPressTarget, { id, remoteId }),
    )
    if (result) dispatch(taskApi.util.upsertQueryData('getTask', id, result))
  }

  return (
    <State query={query}>
      {(task) => {
        const lastStep = steps.data?.find((step) => ['running', 'calling'].includes(step.state))
        const ids =
          task.result.previews?.map((row) => row.content_id) ||
          (task.result.content_id ? [task.result.content_id] : [])
        const featuredImage = task.result.featured_image
        return (
          <section className="stack">
            <section className={compact ? 'task-summary stack' : 'card stack'}>
              <div className="split">
                <h2>{t(compact ? 'previewAndProgress' : 'taskProgress')}</h2>
                <Badge>{task.state}</Badge>
              </div>
              {website.data && (
                <div className="actions muted small">
                  <Globe2 size={16} aria-hidden />
                  <Link href={'/websites/' + website.data.id} dir="auto">
                    {website.data.name}
                  </Link>
                </div>
              )}
              {task.result.site_readiness && (
                <div className="card stack">
                  <h3>{copy('arco_diagnostic_readiness')}</h3>
                  <p dir="auto">{task.result.site_readiness.summary}</p>
                  <p>
                    {copy('seo_audit_pages')}: {task.result.site_readiness.totals?.pages ?? '—'} ·{' '}
                    {copy('seo_audit_posts')}: {task.result.site_readiness.totals?.posts ?? '—'}
                  </p>
                </div>
              )}
              {!compact && task.instruction && (
                <p className="preserve" dir="auto">
                  {task.instruction}
                </p>
              )}
              <div role="status" aria-live="polite">
                {lastStep && <p className="muted small">{executionLabel(lastStep.tool, t)}</p>}
                <TaskProgress
                  completed={task.result.completed_steps}
                  total={task.result.total_steps}
                />
              </div>
              {task.error && (
                <p className="error" role="alert" dir="auto">
                  {task.error}
                </p>
              )}
              {task.state === 'waiting_for_selection' && (
                <div className="stack">
                  <h3>{copy('select_wordpress_target')}</h3>
                  <div className="list-surface">
                    {task.result.target_options?.map((row) => (
                      <div className="work-row" key={row.id}>
                        <span className="row-core">
                          <span className="row-title" dir="auto">
                            {row.title}
                          </span>
                          <span className="row-secondary" dir="ltr">
                            #{row.id}
                          </span>
                        </span>
                        <Badge>{row.status || 'pending'}</Badge>
                        {can('editContent') && (
                          <Button
                            type="button"
                            variant="secondary"
                            disabled={action.busy}
                            onClick={() => selectTarget(row.id)}
                          >
                            {copy('choose_wordpress_target')}
                          </Button>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
              {ids.map((contentId) => (
                <ContentArtifact
                  key={contentId}
                  id={contentId}
                  onRequestChanges={onRequestChanges}
                  onEditingChange={(id, value) =>
                    setEditing((current) => ({ ...current, [id]: value }))
                  }
                />
              ))}
              {featuredImage && (
                <figure className="task-featured-image stack">
                  <figcaption className="muted small">{copy('featured_image')}</figcaption>
                  <ImagePreview
                    asset={{ id: featuredImage.media_id, alt_text: featuredImage.alt_text }}
                  />
                </figure>
              )}
              <div className="actions sticky-approval">
                <ApprovalPanel
                  task={task}
                  steps={steps.data}
                  busy={action.busy}
                  approveDisabled={ids.some((id) => editing[id])}
                  onTransition={transition}
                />
              </div>
              <Feedback action={action} />
              {task.result.text && (
                <p className="preserve" dir="auto">
                  {task.result.text}
                </p>
              )}
              {(task.result.wordpress_results || [task.result]).map((result, index) =>
                result.remote_url || result.remote_edit_url ? (
                  <div className="actions" key={index}>
                    {result.remote_url && (
                      <a
                        className="secondary"
                        href={result.remote_url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        <ExternalLink size={16} aria-hidden />
                        {copy('open_wordpress_result')}
                      </a>
                    )}
                    {result.remote_edit_url && (
                      <a
                        className="secondary"
                        href={result.remote_edit_url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        {copy('edit_in_wordpress')}
                      </a>
                    )}
                  </div>
                ) : null,
              )}
            </section>
            <TaskTimeline task={task} steps={steps.data || []} />
            {!!steps.data?.length && (
              <details className="inline-advanced">
                <summary>{t('technicalDetails')}</summary>
                <div className="actions mt-2">
                  <TaskLogs task={task} steps={steps.data} />
                </div>
              </details>
            )}
          </section>
        )
      }}
    </State>
  )
}
