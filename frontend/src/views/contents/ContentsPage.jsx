'use client'
import { useCopy } from '@/i18n/useCopy'

import Link from 'next/link'

import { useState } from 'react'

import { Badge, DateLabel, Header, Pager, State, Table } from '@/components/common'

import { useDebounce } from '@/hooks/useDebounce'
import { usePagination } from '@/hooks/usePagination'

import { PermissionGuard } from '@/guards/PermissionGuard'
import { routes } from '@/constants/routes'

import { useGetContentsQuery } from '@/api/contentApi'

import { SearchInput } from '@/components/common/SearchInput'

export default function ContentsPage() {
  const copy = useCopy()

  const { page, setPage } = usePagination()
  const [search, setSearch] = useState('')
  const [sort, setSort] = useState('newest')
  const query = useGetContentsQuery({ page, search: useDebounce(search), sort })
  return (
    <>
      <Header
        title={copy('content_studio')}
        description={copy('generate_site_specific_content_review_drafts_and_publish_approved_work')}
      >
        <PermissionGuard permission="editContent" hide>
          <Link className="primary" href={routes.createContent}>
            {copy('create_content')}
          </Link>
        </PermissionGuard>
      </Header>
      <div className="stack">
        <section>
          <div className="section-title">
            <h2>{copy('saved_content')}</h2>
            <div className="filters">
              <SearchInput
                label={copy('search_content')}
                value={search}
                onChange={(value) => {
                  setSearch(value)
                  setPage(1)
                }}
              />
              <label>
                {copy('sort')}
                <select
                  value={sort}
                  onChange={(event) => {
                    setSort(event.target.value)
                    setPage(1)
                  }}
                >
                  <option value="newest">{copy('newest')}</option>
                  <option value="title">{copy('title')}</option>
                </select>
              </label>
            </div>
          </div>
          <State query={query}>
            {(data) => (
              <Table
                columns={[
                  copy('title'),
                  copy('type'),
                  copy('status'),
                  copy('language'),
                  copy('updated'),
                ]}
                rows={data.items}
                render={(row) => [
                  <Link key="0" className="text-link" href={'/contents/' + row.id} dir="auto">
                    {row.title}
                  </Link>,
                  row.kind,
                  <Badge key="2">{row.status}</Badge>,
                  row.language.toUpperCase(),
                  <DateLabel key="4" value={row.updated_at} />,
                ]}
              />
            )}
          </State>
          <Pager data={query.data} onPage={setPage} />
        </section>
      </div>
    </>
  )
}
