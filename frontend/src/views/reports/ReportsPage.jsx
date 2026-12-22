'use client'
import { useCopy } from '@/i18n/useCopy'

import { useState } from 'react'
import { useLocale } from 'next-intl'
import { useGetUsageQuery } from '@/api/reportApi'
import { Header, State, Table } from '@/components/common'
import { PermissionGuard } from '@/guards/PermissionGuard'
import { usePermissions } from '@/hooks/usePermissions'
import { formatNumber } from '@/utils/formatNumber'
import { formatCurrency } from '@/utils/formatCurrency'

export default function ReportsPage() {
  const copy = useCopy()

  const [days, setDays] = useState(30)
  const { can } = usePermissions()
  const query = useGetUsageQuery({ days }, { skip: !can('viewReports') })
  const locale = useLocale()
  return (
    <>
      <Header
        title={copy('reports')}
        description={copy('review_ai_usage_and_estimated_costs_for_the_workspace')}
      />
      <PermissionGuard permission="viewReports">
        <div className="filters">
          <label>
            {copy('period')}
            <select value={days} onChange={(event) => setDays(Number(event.target.value))}>
              <option value={7}>{copy('last_7_days')}</option>
              <option value={30}>{copy('last_30_days')}</option>
              <option value={90}>{copy('last_90_days')}</option>
            </select>
          </label>
        </div>
        <State query={query} empty={copy('no_ai_requests_for_this_period')}>
          {(data) => (
            <Table
              columns={[
                copy('model'),
                copy('requests'),
                copy('input_tokens'),
                copy('output_tokens'),
                copy('average_duration'),
                copy('estimated_cost'),
              ]}
              rows={data.items}
              render={(row) => [
                row.model,
                formatNumber(row.requests, locale),
                formatNumber(row.input_tokens, locale),
                formatNumber(row.output_tokens, locale),
                formatNumber(Math.round(row.average_duration_ms), locale) + ' ms',
                row.estimated_cost_usd === null
                  ? 'Pricing unavailable'
                  : formatCurrency(row.estimated_cost_usd, locale) +
                    (row.priced_requests < row.requests ? ' (partial)' : ''),
              ]}
            />
          )}
        </State>
      </PermissionGuard>
    </>
  )
}
