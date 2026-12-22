'use client'
import { useCopy } from '@/i18n/useCopy'

import { useGetActivityQuery } from '@/api/reportApi'
import { DateLabel, Header, State, Table } from '@/components/common'
import { Button } from '@/components/ui/Button'
import { PermissionGuard } from '@/guards/PermissionGuard'
import { usePagination } from '@/hooks/usePagination'
import { usePermissions } from '@/hooks/usePermissions'

export default function ActivityPage() {
  const copy = useCopy()

  const { page, setPage } = usePagination()
  const { can } = usePermissions()
  const query = useGetActivityQuery({ page }, { skip: !can('viewReports') })
  return (
    <>
      <Header
        title={copy('activity_logs')}
        description={copy('review_workspace_and_execution_events')}
      />
      <PermissionGuard permission="viewReports">
        <State query={query}>
          {(data) => (
            <Table
              columns={[copy('event'), copy('details'), copy('time')]}
              rows={data.items}
              render={(row) => [
                row.event,
                <code key="1">{JSON.stringify(row.detail)}</code>,
                <DateLabel key="2" value={row.created_at} />,
              ]}
            />
          )}
        </State>
        <div className="actions pager">
          <Button variant="secondary" disabled={page === 1} onClick={() => setPage(page - 1)}>
            {copy('previous')}
          </Button>
          <Button
            variant="secondary"
            disabled={(query.currentData?.items.length || 0) < 30}
            onClick={() => setPage(page + 1)}
          >
            {copy('next')}
          </Button>
        </div>
      </PermissionGuard>
    </>
  )
}
