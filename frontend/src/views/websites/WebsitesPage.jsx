'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useState } from 'react'
import { useTranslations } from 'next-intl'
import { ChevronRight, ExternalLink, Globe2, Plus, Sparkles } from 'lucide-react'
import { Badge, DateLabel, Header, Pager, State } from '@/components/common'
import { SearchInput } from '@/components/common/SearchInput'
import { WebsiteActions } from '@/components/websites/WebsiteActions'
import { Button } from '@/components/ui/Button'
import { useDebounce } from '@/hooks/useDebounce'
import { usePagination } from '@/hooks/usePagination'
import { usePermissions } from '@/hooks/usePermissions'
import { useGetWebsitesQuery } from '@/api/websiteApi'
import { useAppDispatch } from '@/redux/hooks'
import { websiteSelected } from '@/redux/slices/websiteSlice'
import { routes } from '@/constants/routes'
import { useCopy } from '@/i18n/useCopy'

export default function WebsitesPage() {
  const copy = useCopy()
  const t = useTranslations('product')
  const dispatch = useAppDispatch()
  const router = useRouter()
  const { can } = usePermissions()
  const [search, setSearch] = useState('')
  const { page, setPage, resetPage } = usePagination()
  const [sort, setSort] = useState('newest')
  const sites = useGetWebsitesQuery({ search: useDebounce(search), page, sort })
  return (
    <>
      <Header title={t('websites')}>
        {can('manageSites') && (
          <Link className="primary" href={routes.createWebsite}>
            <Plus size={16} aria-hidden />
            {t('connectWebsite')}
          </Link>
        )}
      </Header>
      <div className="filters">
        <SearchInput
          label={copy('search_websites')}
          value={search}
          onChange={(value) => {
            setSearch(value)
            resetPage()
          }}
        />
        <label>
          {copy('sort')}
          <select
            value={sort}
            onChange={(event) => {
              setSort(event.target.value)
              resetPage()
            }}
          >
            <option value="newest">{copy('newest')}</option>
            <option value="name">{copy('name')}</option>
          </select>
        </label>
      </div>
      <State query={sites} empty={false}>
        {({ items }) =>
          items.length ? (
            <div className="site-grid">
              {items.map((site) => (
                <article className="card site-tile app-site-tile" key={site.id}>
                  <div className="app-site-heading">
                    <span className="workspace-icon">
                      <Globe2 size={20} aria-hidden />
                    </span>
                    <div className="app-site-copy">
                      <h2 dir="auto">
                        <Link href={routes.websites + '/' + site.id}>{site.name}</Link>
                      </h2>
                      <bdi dir="ltr" className="row-secondary machine-text">
                        {site.url}
                      </bdi>
                    </div>
                    <WebsiteActions
                      site={site}
                      onRemoved={() => {
                        if (page > 1 && items.length === 1) setPage(page - 1)
                      }}
                    />
                  </div>
                  <div className="app-site-status">
                    <Badge>{site.active ? site.connection_status : 'inactive'}</Badge>
                    {site.last_connected_at && (
                      <span className="row-secondary">
                        {t('lastConnectionTest')} · <DateLabel value={site.last_connected_at} />
                      </span>
                    )}
                  </div>
                  <div className="actions app-site-actions">
                    <Link className="secondary" href={routes.websites + '/' + site.id}>
                      {t('websiteOverview')}{' '}
                      <ChevronRight className="directional" size={16} aria-hidden />
                    </Link>
                    {can('editContent') && site.active && (
                      <Button
                        type="button"
                        variant="secondary"
                        onClick={() => {
                          dispatch(websiteSelected(site.id))
                          router.push(routes.chat)
                        }}
                      >
                        <Sparkles size={16} aria-hidden />
                        {t('assistant')}
                      </Button>
                    )}
                    <a
                      className="icon"
                      href={site.url}
                      target="_blank"
                      rel="noreferrer"
                      aria-label={copy('open_wordpress')}
                      title={copy('open_wordpress')}
                    >
                      <ExternalLink size={16} aria-hidden />
                    </a>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="card empty">
              <span className="glyph">
                <Globe2 size={19} aria-hidden />
              </span>
              <p>{search ? copy('no_wordpress_websites_found') : t('emptySites')}</p>
              {!search && can('manageSites') && (
                <Link className="primary" href={routes.createWebsite}>
                  {t('connectWebsite')}
                </Link>
              )}
            </div>
          )
        }
      </State>
      <Pager data={sites.currentData} onPage={setPage} />
    </>
  )
}
