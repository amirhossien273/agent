'use client'
import { useCopy } from '@/i18n/useCopy'

import Link from 'next/link'

import { useState } from 'react'

import { Badge, Header, State, Table } from '@/components/common'

import { useGetSeoEntriesQuery, useGetSeoEntryQuery } from '@/api/seoApi'

import { SeoAuditPanel } from './SeoAuditPanel'
import { useWebsiteContext } from '@/hooks/useWebsiteContext'
import { SeoPreview } from '@/components/contents/SeoPreview'
import { routes } from '@/constants/routes'

export default function SeoPage() {
  const copy = useCopy()
  const { activeSite } = useWebsiteContext()

  const [id, setId] = useState('')
  const rows = useGetSeoEntriesQuery({ limit: 100 })
  const detail = useGetSeoEntryQuery(id, { skip: !id })
  return (
    <>
      <Header
        title={copy('seo_agent')}
        description={copy('review_generated_search_metadata_and_on_page_checks')}
      />
      {activeSite ? (
        <SeoAuditPanel key={activeSite.id} site={activeSite} />
      ) : (
        <div className="card stack">
          <p>{copy('seo_wizard_connect_site')}</p>
          <Link className="primary" href={routes.websites}>
            {copy('websites')}
          </Link>
        </div>
      )}
      <details className="card stack">
        <summary>{copy('seo_wizard_legacy_reports')}</summary>
        <div className="filters">
          <label>
            {copy('content')}
            <select value={id} onChange={(event) => setId(event.target.value)}>
              <option value="">{copy('select_content')}</option>
              {rows.data?.items.map((row) => (
                <option key={row.id} value={row.id}>
                  {row.title}
                </option>
              ))}
            </select>
          </label>
        </div>
        {id && (
          <State query={detail}>
            {(row) => (
              <div className="card stack">
                <div className="split">
                  <h2 dir="auto">{row.title}</h2>
                  <Badge>{row.seo_sync}</Badge>
                </div>
                <SeoPreview document={row.document} />
                {row.document.analysis && (
                  <Table
                    columns={[copy('check'), copy('result')]}
                    rows={Object.entries(row.document.analysis.checks).map(([name, passed]) => ({
                      name,
                      passed,
                    }))}
                    render={(entry) => [
                      entry.name.replaceAll('_', ' '),
                      <Badge key="1">{entry.passed ? 'passed' : 'review'}</Badge>,
                    ]}
                  />
                )}
                <Link href={'/contents/' + id} className="text-link">
                  {copy('edit_content_metadata')}
                </Link>
              </div>
            )}
          </State>
        )}
      </details>
    </>
  )
}
