'use client'

import Link from 'next/link'
import { useState, useRef } from 'react'
import { useCopy } from '@/i18n/useCopy'
import { useWebsiteContext } from '@/hooks/useWebsiteContext'
import { usePermissions } from '@/hooks/usePermissions'
import { Header, TaskLink, State } from '@/components/common'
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

function CsvImportForm({ site, onImported }) {
  const copy = useCopy()
  const [source, setSource] = useState('search_console')
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [current, setCurrent] = useState(null)
  const [previous, setPrevious] = useState(null)
  const [upload, result] = useUploadGrowthImportMutation()
  return (
    <form
      className="card stack"
      onSubmit={async (event) => {
        event.preventDefault()
        if (!current) return
        const fd = new FormData()
        fd.append('source', source)
        fd.append('start', start)
        fd.append('end', end)
        fd.append('current', current)
        if (previous) fd.append('previous', previous)
        try {
          const row = await upload({ site: site.id, body: fd }).unwrap()
          onImported(row)
        } catch {
          /* show API validation errors */
        }
      }}
    >
      <h2>{copy('growth_csv_title')}</h2>
      <p>{copy('growth_csv_help')}</p>
      <label>
        {copy('growth_csv_source')}
        <select value={source} onChange={(e) => setSource(e.target.value)}>
          <option value="search_console">Google Search Console</option>
          <option value="analytics">Google Analytics 4</option>
        </select>
      </label>
      <p className="muted">
        {copy(source === 'search_console' ? 'growth_csv_gsc_columns' : 'growth_csv_ga_columns')}
      </p>
      <div className="filters">
        <label>
          {copy('growth_csv_start')}
          <input type="date" required value={start} onChange={(e) => setStart(e.target.value)} />
        </label>
        <label>
          {copy('growth_csv_end')}
          <input
            type="date"
            required
            min={start || undefined}
            value={end}
            onChange={(e) => setEnd(e.target.value)}
          />
        </label>
      </div>
      <label>
        {copy('growth_csv_current')}
        <input
          type="file"
          accept=".csv,text/csv"
          onChange={(e) => setCurrent(e.target.files?.[0] || null)}
        />
      </label>
      <label>
        {copy('growth_csv_previous')}
        <input
          type="file"
          accept=".csv,text/csv"
          onChange={(e) => setPrevious(e.target.files?.[0] || null)}
        />
      </label>
      <p className="muted">{copy('growth_csv_previous_help')}</p>
      {result.isError && <p role="alert">{result.error?.message || copy('growth_error')}</p>}
      <Button disabled={result.isLoading || !current || !start || !end}>
        {copy('growth_csv_upload')}
      </Button>
    </form>
  )
}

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
  const [selectedImport, setSelectedImport] = useState(null)
  const [showGoogle, setShowGoogle] = useState(false)
  const latestImport = selectedImport || imported.currentData
  const [editing, setEditing] = useState(false)
  const [days, setDays] = useState(28)
  const [taskId, setTaskId] = useState('')
  const [page, setPage] = useState(1)
  const [start, result] = useStartGrowthMutation()
  const key = useRef(null)
  const [disconnect, disconnectResult] = useDisconnectGrowthMutation()
  const task = useGetTaskQuery(taskId, { skip: !taskId, pollingInterval: 2500 })
  const taskRunning =
    taskId && !['completed', 'failed', 'cancelled'].includes(task.currentData?.state)
  const reports = useGetGrowthReportsQuery(
    { website_id: site.id, page },
    { pollingInterval: taskRunning ? 4000 : 0 },
  )
  return (
    <div className="stack">
      <p>{copy('growth_intro')}</p>
      {can('editContent') && (
        <CsvImportForm
          site={site}
          onImported={(row) => {
            setSelectedImport(row)
            key.current = null
          }}
        />
      )}
      {imported.isError && <p role="alert">{imported.error?.message || copy('growth_error')}</p>}
      {latestImport && (
        <section className="card stack">
          <h2>{copy('growth_csv_latest')}</h2>
          <p>
            {copy('growth_source_' + latestImport.source)} · {latestImport.period_start} –{' '}
            {latestImport.period_end}
          </p>
          <p className="muted">{copy('growth_csv_snapshot')}</p>
          {can('editContent') && (
            <Button
              disabled={result.isLoading || !!taskRunning}
              onClick={async () => {
                key.current ||= crypto.randomUUID()
                try {
                  const created = await start({
                    site: site.id,
                    importId: latestImport.id,
                    days: 28,
                    key: key.current,
                  }).unwrap()
                  setTaskId(created.id)
                  setPage(1)
                  key.current = null
                } catch {
                  /* render API error */
                }
              }}
            >
              {copy('growth_csv_analyze')}
            </Button>
          )}
        </section>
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
                disabled={result.isLoading || !!taskRunning}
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
      <div className="split">
        <h2>{copy('growth_history')}</h2>
        <Button variant="secondary" onClick={() => reports.refetch()}>
          {copy('workflow_retry')}
        </Button>
      </div>
      <State query={reports} empty={copy('growth_empty')}>
        {(data) => data.items.map((row) => <GrowthReport key={row.id} report={row} />)}
      </State>
      <div className="split">
        <Button variant="secondary" disabled={page === 1} onClick={() => setPage((v) => v - 1)}>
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
    </div>
  )
}

export default function GrowthPage() {
  const copy = useCopy()
  const { activeSite } = useWebsiteContext()
  return (
    <>
      <Header title={copy('growth_agent')} />
      {activeSite ? (
        <GrowthWorkspace key={activeSite.id} site={activeSite} />
      ) : (
        <Link href={routes.websites}>{copy('seo_wizard_connect_site')}</Link>
      )}
    </>
  )
}
