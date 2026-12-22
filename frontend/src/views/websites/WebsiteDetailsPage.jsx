'use client'

import Link from 'next/link'
import { useParams, useRouter } from 'next/navigation'
import { useState } from 'react'
import { useTranslations } from 'next-intl'
import { ArrowLeft, ExternalLink, Sparkles } from 'lucide-react'
import { Badge, DateLabel, Header, State } from '@/components/common'
import { SectionTabs } from '@/components/common/SectionTabs'
import BrandProfileForm from '@/components/forms/BrandProfileForm'
import { ConnectionTest } from '@/components/websites/ConnectionTest'
import RemoteCollection from '@/components/websites/RemoteCollection'
import { WebsiteActions } from '@/components/websites/WebsiteActions'
import { useGetBrandProfileQuery } from '@/api/brandProfileApi'
import { useGetWebsiteQuery } from '@/api/websiteApi'
import { routes } from '@/constants/routes'
import { usePermissions } from '@/hooks/usePermissions'
import { useCopy } from '@/i18n/useCopy'
import { useAppDispatch } from '@/redux/hooks'
import { draftPrepared } from '@/redux/slices/conversationSlice'
import { websiteSelected } from '@/redux/slices/websiteSlice'

function BrandSetup({ site }) {
  const query = useGetBrandProfileQuery(site.id)
  return (
    <State query={query}>{(profile) => <BrandProfileForm id={site.id} profile={profile} />}</State>
  )
}

function Details({ site }) {
  const t = useTranslations('product')
  const copy = useCopy()
  const { can } = usePermissions()
  const dispatch = useAppDispatch()
  const router = useRouter()
  const [selected, setSelected] = useState('overview')
  const [collection, setCollection] = useState('media')
  const connected = site.active && site.connection_status === 'connected'
  const manageable = can('manageSites')
  const items = [
    'overview',
    'pages',
    'posts',
    ...(manageable ? ['brandContext', 'siteSettings'] : []),
  ].map((key) => ({ key, title: t(key) }))

  function start(prompt) {
    dispatch(websiteSelected(site.id))
    if (prompt) dispatch(draftPrepared({ text: prompt }))
    router.push(routes.chat)
  }

  return (
    <>
      <Header title={site.name} description={<bdi dir="ltr">{site.url}</bdi>}>
        <a className="secondary" href={site.url} target="_blank" rel="noreferrer">
          <ExternalLink size={16} aria-hidden />
          {copy('open_wordpress')}
        </a>
        {can('editContent') && site.active && (
          <button type="button" className="primary" onClick={() => start()}>
            <Sparkles size={16} aria-hidden />
            {t('startConversation')}
          </button>
        )}
        <WebsiteActions site={site} onRemoved={() => router.replace(routes.websites)} />
      </Header>
      <SectionTabs
        label={t('contentCollections')}
        items={items}
        selected={selected}
        onSelect={setSelected}
      >
        {selected === 'overview' && (
          <div className="stack">
            <section className="card details-grid">
              <div>
                <p className="muted small">{copy('connection')}</p>
                <Badge>{site.active ? site.connection_status : 'inactive'}</Badge>
              </div>
              <div>
                <p className="muted small">{t('lastConnectionTest')}</p>
                <DateLabel value={site.last_connected_at} />
              </div>
              <div>
                <p className="muted small">{copy('website_type')}</p>
                <p>{t('type_' + site.website_type)}</p>
              </div>
              {manageable && (
                <div>
                  <ConnectionTest id={site.id} />
                </div>
              )}
            </section>
            {connected && (
              <details className="inline-advanced">
                <summary>{t('advanced')}</summary>
                <label>
                  {copy('wordpress_collections')}
                  <select
                    value={collection}
                    onChange={(event) => setCollection(event.target.value)}
                  >
                    <option value="media">{t('media')}</option>
                    <option value="categories">{copy('categories')}</option>
                    <option value="tags">{copy('tags')}</option>
                  </select>
                </label>
                <RemoteCollection
                  key={collection}
                  site={site}
                  collection={collection}
                  onStart={start}
                />
              </details>
            )}
          </div>
        )}
        {['pages', 'posts'].includes(selected) &&
          (connected ? (
            <RemoteCollection key={selected} site={site} collection={selected} onStart={start} />
          ) : (
            <div className="card stack">
              <p>{t('connectionNeeded')}</p>
              {manageable && <ConnectionTest id={site.id} />}
            </div>
          ))}
        {selected === 'brandContext' && <BrandSetup site={site} />}
        {selected === 'siteSettings' && (
          <section className="card stack">
            <div className="actions">
              <Link className="secondary" href={routes.websites + '/' + site.id + '/edit'}>
                {copy('edit_website')}
              </Link>
              <ConnectionTest id={site.id} />
            </div>
          </section>
        )}
      </SectionTabs>
    </>
  )
}

export default function WebsiteDetailsPage() {
  const t = useTranslations('product')
  const { id } = useParams()
  const query = useGetWebsiteQuery(id)
  return (
    <>
      <Link className="text-link website-detail-back" href={routes.websites}>
        <ArrowLeft size={17} className="directional" aria-hidden />
        {t('backToWebsites')}
      </Link>
      <State query={query}>{(site) => <Details key={site.id} site={site} />}</State>
    </>
  )
}
