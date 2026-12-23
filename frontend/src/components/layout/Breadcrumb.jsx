'use client'

import Link from 'next/link'
import { useParams, usePathname } from 'next/navigation'
import { useMemo } from 'react'
import { useTranslations } from 'next-intl'
import { agentApi } from '@/api/agentApi'
import { contentApi } from '@/api/contentApi'
import { conversationApi } from '@/api/conversationApi'
import { websiteApi } from '@/api/websiteApi'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { characterName, agentCharacters } from '@/config/agentCharacters'
import { routes } from '@/constants/routes'
import { useAppSelector } from '@/redux/hooks'

const pages = {
  [routes.dashboard]: { label: 'product.home' },
  [routes.websites]: { label: 'product.websites' },
  [routes.createWebsite]: { label: 'product.connectWebsite', parent: routes.websites },
  [routes.chat]: { label: 'product.assistant' },
  [routes.conversations]: { label: 'nav.conversations', parent: routes.chat },
  [routes.contents]: { label: 'product.content' },
  [routes.createContent]: { label: 'product.guidedContent', parent: routes.contents },
  [routes.tasks]: { label: 'product.tasks' },
  [routes.settings]: { label: 'product.settings' },
  ['/settings/models']: { label: 'product.models', parent: routes.settings },
  [routes.agents]: { label: 'nav.agents', parent: routes.settings },
  [routes.brands]: { label: 'product.brands', parent: routes.settings },
  [routes.media]: { label: 'product.media', parent: routes.settings },
  [routes.seo]: { label: 'product.seoAgent' },
  [routes.growth]: { label: 'product.growthAgent' },
  [routes.strategy]: { label: 'product.strategyAgent' },
  [routes.workflows]: { label: 'product.workflowAgent' },
  [routes.templates]: { label: 'product.templates', parent: routes.settings },
  [routes.reports]: { label: 'product.reports', parent: routes.settings },
  [routes.activity]: { label: 'product.activity' },
  [routes.profile]: { label: 'nav.profile' },
}

const details = {
  [routes.websites]: {
    label: 'product.websiteOverview',
    endpoint: websiteApi.endpoints.getWebsite,
  },
  [routes.conversations]: {
    label: 'product.conversation',
    endpoint: conversationApi.endpoints.getConversation,
  },
  [routes.contents]: { label: 'product.contentDetails', endpoint: contentApi.endpoints.getContent },
  [routes.agents]: { label: 'nav.agents', endpoint: agentApi.endpoints.getAgent },
  [routes.tasks]: { label: 'copy.task_details' },
}

function ancestors(href) {
  const page = pages[href]
  return [...(page.parent ? ancestors(page.parent) : []), { href, label: page.label }]
}

export function Breadcrumb() {
  const pathname = usePathname()
  const t = useTranslations()
  const product = useTranslations('product')
  const { id } = useParams()
  const section = '/' + pathname.split('/')[1]
  const detailHref = typeof id === 'string' ? section + '/' + encodeURIComponent(id) : undefined
  const editingWebsite = section === routes.websites && pathname === detailHref + '/edit'
  const detail = pathname === detailHref || editingWebsite ? details[section] : undefined
  const endpoint = detail?.endpoint
  const selectDetail = useMemo(() => endpoint?.select(id), [endpoint, id])
  const title = useAppSelector((state) => {
    const data = selectDetail?.(state).data
    return data?.title || data?.name
  })

  if (pathname === routes.dashboard || (!pages[pathname] && !detail)) return null

  const trail = [
    { href: routes.dashboard, label: 'product.home' },
    ...ancestors(detail ? section : pathname),
  ]
  if (detail) trail.push({ href: detailHref, label: detail.label, title })
  if (editingWebsite) trail.push({ href: pathname, label: 'copy.edit_website' })

  return (
    <nav className="page-trail" aria-label={t('product.pageTrail')}>
      <ol>
        {trail.map(({ href, label, title }, index) => {
          const key = label.startsWith('product.') ? label.slice(8) : ''
          const text =
            title ||
            (agentCharacters[key] ? characterName(product, key) + ' · ' + t(label) : t(label))
          const current = index === trail.length - 1
          return (
            <li key={href}>
              {index > 0 && (
                <MaterialSymbol name="chevron_right" size={15} className="directional" />
              )}
              {current ? (
                <span aria-current="page" title={text}>
                  <bdi>{text}</bdi>
                </span>
              ) : (
                <Link href={href} title={text}>
                  <bdi>{text}</bdi>
                </Link>
              )}
            </li>
          )
        })}
      </ol>
    </nav>
  )
}
