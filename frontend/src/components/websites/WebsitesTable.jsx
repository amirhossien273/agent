'use client'
import { useCopy } from '@/i18n/useCopy'

import { DateLabel, Table } from '@/components/common'
import { ConnectionStatus } from './ConnectionStatus'
import { WebsiteCard } from './WebsiteCard'

export function WebsitesTable({ rows }) {
  const copy = useCopy()

  return (
    <Table
      columns={[copy('website'), copy('type'), copy('connection'), copy('last_verified')]}
      rows={rows}
      render={(site) => [
        <WebsiteCard key="0" site={site} />,
        site.website_type,
        <ConnectionStatus key="2" site={site} />,
        <DateLabel key="3" value={site.last_connected_at} />,
      ]}
    />
  )
}
