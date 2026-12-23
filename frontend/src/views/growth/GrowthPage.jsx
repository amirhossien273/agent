'use client'

import Link from 'next/link'
import { useState, useRef, useEffect } from 'react'
import { AgentHeading } from '@/components/agents/AgentCharacter'
import { useCopy } from '@/i18n/useCopy'
import { useWebsiteContext } from '@/hooks/useWebsiteContext'
import { usePermissions } from '@/hooks/usePermissions'
import { TaskLink, State } from '@/components/common'
import { Button } from '@/components/ui/Button'
import { useGetTaskQuery } from '@/api/taskApi'
import {
  useGetGrowthImportQuery,
  useUploadGrowthImportMutation,
  useGetGrowthConnectionQuery,
  useSaveGrowthConnectionMutation,
  useDisconnectGrowthMutation,
  useStartGrowthMutation,
  useGetGrowthReportsQuery,
} from '@/api/growthApi'
import { routes } from '@/constants/routes'
import { GrowthWizard } from './GrowthWizard'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import {
  Dialog,
  DialogTrigger,
  DialogContent,
  DialogTitle,
  DialogDescription,
  DialogClose,
} from '@/components/ui/Dialog'

function ConnectionForm({ site, connection, close }) {
  const copy = useCopy()
  const [ga, setGa] = useState(connection?.ga_property_id || '')
  const [search, setSearch] = useState(connection?.search_property || '')
  const [credentials, setCredentials] = useState('')
  const [localError, setLocalError] = useState('')
  const [save, result] = useSaveGrowthConnectionMutation()
  return (
    <form
      className="card stack"
      onSubmit={async (event) => {
        event.preventDefault()
        setLocalError('')
        let account = null
        if (credentials.trim()) {
          try {
            account = JSON.parse(credentials)
            if (account.type !== 'service_account' || !account.client_email || !account.private_key)
              throw new Error()
          } catch {
            setLocalError(copy('growth_bad_credentials'))
            return
          }
        }
        try {
          await save({
            site: site.id,
            body: {
              ga_property_id: ga.trim() || null,
              search_property: search.trim() || null,
              ...(account
                ? { client_email: account.client_email, private_key: account.private_key }
                : {}),
            },
          }).unwrap()
          setCredentials('')
          close()
        } catch {
          /* use mutation error */
        }
      }}
    >
      <h2>{copy('growth_connect')}</h2>
      <p>{copy('growth_connect_help')}</p>
      <label>
        {copy('growth_ga_property')}
        <input
          inputMode="numeric"
          pattern="[0-9]+"
          value={ga}
          onChange={(e) => setGa(e.target.value)}
          placeholder="123456789"
        />
      </label>
      <label>
        {copy('growth_search_property')}
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="sc-domain:example.com"
          dir="ltr"
        />
      </label>
      <label>
        {copy('growth_credential')}
        <textarea
          className="strategy-goal-input"
          autoComplete="off"
          spellCheck={false}
          value={credentials}
          onChange={(e) => setCredentials(e.target.value)}
          required={!connection?.configured}
          dir="ltr"
        />
      </label>
      <p className="muted">{copy('growth_credential_help')}</p>
      {localError && <p role="alert">{localError}</p>}
      {result.isError && <p role="alert">{result.error?.message || copy('growth_error')}</p>}
      <Button disabled={result.isLoading || (!ga.trim() && !search.trim())}>
        {copy('growth_save_connection')}
      </Button>
    </form>
  )
}

function GrowthReport({ report }) {
  const copy = useCopy()
  return (
    <article className="card stack">
      <h2>
        {report.period_start} – {report.period_end}
      </h2>
      <p className="muted">
        {report.import_id && <>{copy('growth_csv_snapshot')} · </>}
        {copy('growth_previous_period')}: {report.previous_start} – {report.previous_end} ·{' '}
        <TaskLink id={report.task_id} />
      </p>
      {Object.entries(report.metrics || {}).map(([source, data]) => (
        <section key={source} className="stack">
          <h3>{copy('growth_source_' + source)}</h3>
          <div className="seo-choice-grid">
            {Object.entries(data.current.totals || {}).map(([key, value]) => (
              <div className="card" key={key}>
                <p>{copy('growth_metric_' + key)}</p>
                <strong dir="ltr">
                  {key === 'ctr'
                    ? (value * 100).toFixed(2) + '%'
                    : Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 })}
                </strong>
                <p className="muted">
                  {copy('growth_previous_period')}:{' '}
                  {data.previous.totals?.[key] == null
                    ? '—'
                    : key === 'ctr'
                      ? (data.previous.totals[key] * 100).toFixed(2) + '%'
                      : Number(data.previous.totals[key]).toLocaleString(undefined, {
                          maximumFractionDigits: 2,
                        })}
                </p>
              </div>
            ))}
          </div>
          {!data.current.totals && <p>{copy('growth_no_data')}</p>}
          <details>
            <summary>{copy('growth_top_pages')}</summary>
            <p className="muted">{copy('growth_coverage')}</p>
            <div className="seo-target-list">
              {(data.current.pages.rows || []).map((row, i) => (
                <div className="card" key={i}>
                  <bdi>{row.page}</bdi>
                  <p>
                    {Object.entries(row)
                      .filter(([k]) => k !== 'page')
                      .map(
                        ([k, v]) =>
                          copy('growth_metric_' + k) +
                          ': ' +
                          (k === 'ctr'
                            ? (v * 100).toFixed(2) + '%'
                            : Number(v).toLocaleString(undefined, { maximumFractionDigits: 2 })),
                      )
                      .join(' · ')}
                  </p>
                </div>
              ))}
            </div>
          </details>
        </section>
      ))}
      <h3>{copy('growth_findings')}</h3>
      {(report.findings || []).length === 0 && <p>{copy('growth_no_comparison')}</p>}
      {(report.findings || []).map((item, index) => (
        <div key={index} className="card">
          <strong>
            {copy('growth_metric_' + item.metric)} · {copy('growth_direction_' + item.direction)}
          </strong>
          <p>
            <bdi>{item.page || copy('growth_whole_site')}</bdi> ·{' '}
            <bdi>
              {item.change_percent == null
                ? item.metric === 'ctr'
                  ? (item.current * 100).toFixed(2) + '%'
                  : Number(item.current).toLocaleString()
                : item.change_percent + '%'}
            </bdi>
          </p>
        </div>
      ))}
    </article>
  )
}

function GrowthWorkspace({ site }) {
  const copy = useCopy()
  const { can } = usePermissions()
  const connection = useGetGrowthConnectionQuery(site.id)
  const imported = useGetGrowthImportQuery(site.id)
  const [showGoogle, setShowGoogle] = useState(false)
  const [editing, setEditing] = useState(false)
  const [days, setDays] = useState(28)
  const [taskId, setTaskId] = useState('')
  const [page, setPage] = useState(1)
  const [start, result] = useStartGrowthMutation()
  const key = useRef(null)
  const csvKey = useRef(null)
  const [upload, uploadResult] = useUploadGrowthImportMutation()
  const [wizardVersion, setWizardVersion] = useState(0)
  const [historyOpen, setHistoryOpen] = useState(false)
  const [disconnect, disconnectResult] = useDisconnectGrowthMutation()
  const task = useGetTaskQuery(taskId, { skip: !taskId, pollingInterval: 2500 })
  const taskRunning =
    taskId && !['completed', 'failed', 'cancelled'].includes(task.currentData?.state)
  const reports = useGetGrowthReportsQuery(
    { website_id: site.id, page },
    { pollingInterval: taskRunning ? 4000 : 0 },
  )
  const currentReports = useGetGrowthReportsQuery(
    { website_id: site.id, page: 1 },
    { skip: !taskId, pollingInterval: taskRunning ? 4000 : 0 },
  )
  const { refetch: refetchReports } = currentReports
  useEffect(() => {
    if (taskId && !taskRunning) refetchReports()
  }, [taskId, taskRunning, refetchReports])

  async function finishCsv(values) {
    try {
      let row = values.savedImport
      if (!row) {
        const fd = new FormData()
        fd.append('source', values.source)
        fd.append('start', values.start)
        fd.append('end', values.end)
        fd.append('current', values.current)
        if (values.previous) fd.append('previous', values.previous)
        row = await upload({ site: site.id, body: fd }).unwrap()
      }
      if (csvKey.current?.importId !== row.id) {
        csvKey.current = { importId: row.id, key: crypto.randomUUID() }
      }
      const created = await start({
        site: site.id,
        importId: row.id,
        days: 28,
        key: csvKey.current.key,
      }).unwrap()
      setTaskId(created.id)
      setPage(1)
      csvKey.current = null
      setWizardVersion((v) => v + 1)
    } catch {
      /* render upload or request error without losing wizard selections */
    }
  }

  return (
    <section className="card stack">
      <div className="seo-panel-heading">
        <h2>{copy('growth_new_report')}</h2>
        <Dialog open={historyOpen} onOpenChange={setHistoryOpen}>
          <DialogTrigger asChild>
            <Button type="button" variant="secondary" className="seo-history-trigger">
              <MaterialSymbol name="history" size={20} /> {copy('seo_audit_history')}
            </Button>
          </DialogTrigger>
          <DialogContent className="seo-history-panel">
            <div className="split">
              <DialogTitle>{copy('growth_history')}</DialogTitle>
              <DialogClose asChild>
                <Button type="button" variant="icon" aria-label={copy('seo_history_close')}>
                  <MaterialSymbol name="close" size={22} />
                </Button>
              </DialogClose>
            </div>
            <DialogDescription>
              {copy('seo_history_description', { site: site.name || site.url || '' })}
            </DialogDescription>
            <Button variant="secondary" type="button" onClick={() => reports.refetch()}>
              {copy('workflow_retry')}
            </Button>
            <State query={reports} empty={copy('growth_empty')}>
              {(data) => data.items.map((row) => <GrowthReport key={row.id} report={row} />)}
            </State>
            <div className="split">
              <Button
                variant="secondary"
                disabled={page === 1}
                onClick={() => setPage((v) => v - 1)}
              >
                {copy('seo_audit_previous')}
              </Button>
              <Button
                variant="secondary"
                disabled={page * 5 >= (reports.currentData?.total || 0)}
                onClick={() => setPage((v) => v + 1)}
              >
                {copy('seo_audit_next')}
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>
      {can('editContent') && (
        <GrowthWizard
          key={wizardVersion}
          site={site}
          latest={imported.currentData}
          busy={uploadResult.isLoading || result.isLoading || !!taskRunning}
          onFinish={finishCsv}
        />
      )}
      {imported.isError && <p role="alert">{imported.error?.message || copy('growth_error')}</p>}
      {uploadResult.isError && (
        <p role="alert">{uploadResult.error?.message || copy('growth_error')}</p>
      )}
      {taskId && (
        <p>
          <TaskLink id={taskId} /> · {task.currentData?.state || copy('strategy_loading')}{' '}
          {task.currentData?.error || ''}
        </p>
      )}
      {result.isError && <p role="alert">{result.error?.message || copy('growth_error')}</p>}
      <Button variant="secondary" onClick={() => setShowGoogle((v) => !v)}>
        {copy('growth_optional_google')}
      </Button>
      {showGoogle && (
        <section className="stack">
          {connection.isError && (
            <p role="alert">{connection.error?.message || copy('growth_error')}</p>
          )}
          {can('manageSites') && (
            <div className="split">
              <Button variant="secondary" onClick={() => setEditing((v) => !v)}>
                {copy('growth_connect')}
              </Button>
              {!!connection.currentData?.configured && (
                <Button
                  variant="secondary"
                  disabled={disconnectResult.isLoading}
                  onClick={() => disconnect(site.id)}
                >
                  {copy('growth_disconnect')}
                </Button>
              )}
            </div>
          )}
          {editing && can('manageSites') && (
            <ConnectionForm
              site={site}
              connection={connection.currentData}
              close={() => setEditing(false)}
            />
          )}
          {!connection.isLoading && !connection.currentData?.configured && (
            <p>{copy('growth_not_connected')}</p>
          )}
          {disconnectResult.isError && (
            <p role="alert">{disconnectResult.error?.message || copy('growth_error')}</p>
          )}
          {connection.currentData?.configured && can('editContent') && (
            <section className="card stack">
              <h2>{copy('growth_new_report')}</h2>
              <label>
                {copy('growth_days')}
                <select
                  value={days}
                  onChange={(e) => {
                    setDays(Number(e.target.value))
                    key.current = null
                  }}
                >
                  {[7, 28, 30, 90].map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </select>
              </label>
              <Button
                disabled={uploadResult.isLoading || result.isLoading || !!taskRunning}
                onClick={async () => {
                  key.current ||= crypto.randomUUID()
                  try {
                    const created = await start({ site: site.id, days, key: key.current }).unwrap()
                    setTaskId(created.id)
                    setPage(1)
                    key.current = null
                  } catch {
                    /* render API error */
                  }
                }}
              >
                {copy('growth_run')}
              </Button>
              {result.isError && (
                <p role="alert">{result.error?.message || copy('growth_error')}</p>
              )}
              {taskId && (
                <p>
                  <TaskLink id={taskId} /> · {task.currentData?.state || copy('strategy_loading')}{' '}
                  {task.currentData?.error || ''}
                </p>
              )}
            </section>
          )}
        </section>
      )}
      {taskId && !taskRunning && (
        <State query={currentReports} empty={copy('growth_empty')}>
          {(data) =>
            data.items
              .filter((row) => row.task_id === taskId)
              .map((row) => <GrowthReport key={row.id} report={row} />)
          }
        </State>
      )}
    </section>
  )
}

export default function GrowthPage() {
  const copy = useCopy()
  const { activeSite } = useWebsiteContext()
  return (
    <>
      <AgentHeading agent="growthAgent" title={copy('growth_agent')} />
      {activeSite ? (
        <GrowthWorkspace key={activeSite.id} site={activeSite} />
      ) : (
        <Link href={routes.websites}>{copy('seo_wizard_connect_site')}</Link>
      )}
    </>
  )
}
