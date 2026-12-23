'use client'

import Link from 'next/link'
import { useCopy } from '@/i18n/useCopy'
import { useGetGrowthImportQuery } from '@/api/growthApi'
import { usePermissions } from '@/hooks/usePermissions'
import { routes, websiteLink } from '@/constants/routes'
import { Button } from '@/components/ui/Button'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { BrandReadiness } from './BrandReadiness'

function StatusIcon({ state }) {
  return (
    <MaterialSymbol
      name={state === 'ready' ? 'check_circle' : state === 'missing' ? 'info' : 'help'}
      size={25}
      className={'arco-preparation-icon ' + state}
    />
  )
}

export function ArcoSitePreparation({ site }) {
  const copy = useCopy()
  const { can } = usePermissions()
  const csv = useGetGrowthImportQuery(site.id, { refetchOnMountOrArgChange: true })
  const connected = site.connection_status === 'connected'
  const hasConnectionStatus = ['connected', 'failed', 'untested', 'inactive'].includes(
    site.connection_status,
  )
  const wpState = connected ? 'ready' : hasConnectionStatus ? 'missing' : 'unknown'
  const csvState = csv.isError
    ? 'unknown'
    : csv.currentData === undefined
      ? 'unknown'
      : csv.currentData
        ? 'ready'
        : 'missing'
  return (
    <section className="stack arco-preparation">
      <div>
        <h2>{copy('arco_preparation_title')}</h2>
        <p className="muted">
          {copy('arco_preparation_help', { site: site.name || site.url || '' })}
        </p>
      </div>
      <div className="arco-preparation-grid">
        <article className="card stack">
          <div className="split">
            <h3>{copy('arco_preparation_wordpress')}</h3>
            <StatusIcon state={wpState} />
          </div>
          <strong>
            {copy(
              connected
                ? 'arco_wordpress_ready'
                : hasConnectionStatus
                  ? 'arco_wordpress_missing'
                  : 'arco_preparation_unknown',
            )}
          </strong>
          <p className="muted">
            {copy(connected ? 'arco_wordpress_ready_help' : 'arco_wordpress_missing_help')}
          </p>
          {site.last_connected_at && (
            <p className="muted small">
              {copy('arco_preparation_last_verified')}:{' '}
              {new Date(site.last_connected_at).toLocaleString()}
            </p>
          )}
          <Link
            className="secondary"
            href={
              connected || !can('manageSites')
                ? websiteLink(site.id)
                : websiteLink(site.id) + '/edit'
            }
          >
            {copy(connected ? 'arco_preparation_site' : 'arco_preparation_connection')}
          </Link>
        </article>
        <article className="card stack">
          <div className="split">
            <h3>{copy('arco_preparation_csv')}</h3>
            <StatusIcon state={csvState} />
          </div>
          <strong>
            {copy(
              csvState === 'ready'
                ? 'arco_csv_ready'
                : csvState === 'missing'
                  ? 'arco_csv_missing'
                  : 'arco_preparation_unknown',
            )}
          </strong>
          {csvState === 'ready' && (
            <p>
              {copy('growth_source_' + csv.currentData.source)} ·{' '}
              <bdi>
                {csv.currentData.period_start} – {csv.currentData.period_end}
              </bdi>
            </p>
          )}
          <p className="muted">
            {copy(csvState === 'ready' ? 'growth_csv_snapshot' : 'arco_csv_optional_help')}
          </p>
          {csv.isError && <p role="alert">{copy('growth_error')}</p>}
          {csv.isError && (
            <Button type="button" variant="secondary" onClick={() => csv.refetch()}>
              {copy('workflow_retry')}
            </Button>
          )}
          <Link className="secondary" href={routes.growth}>
            {copy(
              csvState === 'ready' || !can('editContent')
                ? 'growth_agent'
                : 'arco_preparation_upload_csv',
            )}
          </Link>
        </article>
      </div>
      <BrandReadiness key={site.id} site={site} />
    </section>
  )
}
