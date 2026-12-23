'use client'

import { useTranslations } from 'next-intl'
import { ArcoStart } from '@/components/workflows/ArcoStart'
import { useWebsiteContext } from '@/hooks/useWebsiteContext'
import { WorkspaceCards } from '@/components/layout/WorkspaceCards'

/*
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useRef, useState } from 'react'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { WorkspaceTools } from '@/components/layout/WorkspaceCards'
import { useGetAiModelsQuery } from '@/api/aiModelApi'
import { useGetContentsQuery } from '@/api/contentApi'
import { useGetConversationsQuery } from '@/api/conversationApi'
import { useGetTasksQuery } from '@/api/taskApi'
import { useGetWebsitesQuery } from '@/api/websiteApi'
import { PromptSuggestions } from '@/components/agents/PromptSuggestions'
import { Badge, DateLabel, State, SitePicker } from '@/components/common'
import { Button } from '@/components/ui/Button'
import { routes, tasksLink } from '@/constants/routes'
import { terminalTaskStatuses } from '@/constants/statuses'
import { usePermissions } from '@/hooks/usePermissions'
import { useAppDispatch, useAppSelector } from '@/redux/hooks'
import { selectWebsiteId } from '@/redux/selectors/websiteSelectors'
import { draftPrepared } from '@/redux/slices/conversationSlice'
import { websiteSelected } from '@/redux/slices/websiteSlice'

function WorkspaceContext({ site, models, canManageSite, canManageModels, loading }) {
  const t = useTranslations('product')
  const active = models.data?.items.filter((model) => model.active) || []
  const selectedModel =
    active.find((model) => model.id === site?.provider_id) ||
    active.find((model) => model.is_default)
  const siteHref = site ? routes.websites + '/' + site.id : routes.createWebsite
  return (
    <aside className="workspace-context">
      <div className="workspace-section-heading">
        <h2>{t('workspaceContext')}</h2>
      </div>
      <div className="workspace-context-item">
        <span className="workspace-icon">
          <MaterialSymbol name="language" size={22} />
        </span>
        <div className="workspace-context-copy">
          <span className="workspace-kicker">{t('siteContext')}</span>
          <strong dir="auto">{site?.name || t(loading ? 'working' : 'noSelectedSite')}</strong>
          {site ? (
            <bdi dir="ltr" className="workspace-domain">
              {new URL(site.url).hostname}
            </bdi>
          ) : (
            <span className="muted small">{t('emptySites')}</span>
          )}
        </div>
        {site && <Badge>{site.connection_status}</Badge>}
      </div>
      {site || canManageSite ? (
        <Link className="workspace-context-link" href={siteHref}>
          {t(site ? 'websiteOverview' : 'connectWebsite')}
          <MaterialSymbol name="chevron_right" size={20} className="directional" />
        </Link>
      ) : null}
      <div className="workspace-context-item workspace-model">
        <span className="workspace-icon">
          <MaterialSymbol name="memory" size={22} />
        </span>
        <div className="workspace-context-copy">
          <span className="workspace-kicker">{t('model')}</span>
          <strong dir="auto">
            {selectedModel?.name ||
              t(active.length ? 'modelAvailable' : models.isLoading ? 'working' : 'setupAI')}
          </strong>
        </div>
        {canManageModels && (
          <Link
            className="icon workspace-model-link"
            href="/settings/models"
            aria-label={t('models')}
            title={t('models')}
          >
            <MaterialSymbol name="chevron_right" size={20} className="directional" />
          </Link>
        )}
      </div>
    </aside>
  )
}

function WorkShelf({ list, options, selected, select }) {
  const t = useTranslations('product')
  return (
    <section className="workspace-activity">
      <div className="workspace-section-heading">
        <h2>{t('recentWork')}</h2>
        <Link className="workspace-text-action" href={list.link}>
          {t('viewAll')} <MaterialSymbol name="chevron_right" size={19} className="directional" />
        </Link>
      </div>
      <div className="workspace-segment" role="group" aria-label={t('recentWork')}>
        {options.map(({ id, label, icon }) => (
          <button type="button" key={id} aria-pressed={selected === id} onClick={() => select(id)}>
            <MaterialSymbol name={selected === id ? 'check' : icon} size={18} />
            {t(label)}
          </button>
        ))}
      </div>
      <State query={list.query} empty={false}>
        {(data) => {
          const rows = list.items(data)
          return rows.length ? (
            <div className="workspace-work-list">
              {rows.slice(0, 5).map((row) => {
                const { href, title, detail, status } = list.render(row)
                return (
                  <Link className="work-row" href={href} key={row.id}>
                    <span className="workspace-icon">
                      <MaterialSymbol name={list.icon} size={20} />
                    </span>
                    <span className="row-core">
                      <span className="row-title" dir="auto">
                        {title}
                      </span>
                      {detail && <span className="row-secondary">{detail}</span>}
                    </span>
                    {status && <Badge>{status}</Badge>}
                    <MaterialSymbol name="chevron_right" size={20} className="directional muted" />
                  </Link>
                )
              })}
            </div>
          ) : (
            <div className="workspace-panel-empty">
              <span className="workspace-icon">
                <MaterialSymbol name={list.icon} size={20} />
              </span>
              <p>{t(list.empty)}</p>
            </div>
          )
        }}
      </State>
    </section>
  )
}

const sections = [
  { id: 'conversations', label: 'conversation', icon: 'chat_bubble' },
  { id: 'content', label: 'content', icon: 'article' },
  { id: 'tasks', label: 'activeTasks', icon: 'checklist' },
]

function DashboardDetails() {
  const t = useTranslations('product')
  const router = useRouter()
  const dispatch = useAppDispatch()
  const { can } = usePermissions()
  const siteId = useAppSelector(selectWebsiteId)
  const [prompt, setPrompt] = useState('')
  const [section, setSection] = useState('conversations')
  const composer = useRef(null)
  const websites = useGetWebsitesQuery({ limit: 100 })
  const conversations = useGetConversationsQuery()
  const contents = useGetContentsQuery(
    { limit: 6, sort: 'newest' },
    { skip: section !== 'content' },
  )
  const tasks = useGetTasksQuery(
    { limit: 12 },
    { skip: section !== 'tasks', pollingInterval: 10000 },
  )
  const models = useGetAiModelsQuery()
  const sites = websites.data?.items || []
  const selected =
    sites.find((item) => item.id === siteId && item.active) || sites.find((item) => item.active)
  const canEdit = can('editContent')
  const canManageSite = can('manageSites')

  function openAssistant(event) {
    event.preventDefault()
    if (!selected || !prompt.trim()) return
    dispatch(websiteSelected(selected.id))
    dispatch(draftPrepared({ text: prompt }))
    router.push(routes.chat)
  }

  const lists = {
    conversations: {
      link: routes.conversations,
      query: conversations,
      items: (data) => data.items,
      empty: 'emptyConversations',
      render: (item) => ({
        href: routes.conversations + '/' + item.id,
        title: item.title,
        detail: <DateLabel value={item.created_at} />,
      }),
    },
    content: {
      link: routes.contents,
      query: contents,
      items: (data) => data.items,
      empty: 'emptyContent',
      render: (item) => ({
        href: routes.contents + '/' + item.id,
        title: item.title,
        status: item.status,
      }),
    },
    tasks: {
      link: routes.tasks,
      query: tasks,
      items: (data) => data.items.filter((item) => !terminalTaskStatuses.has(item.state)),
      empty: 'emptyTasks',
      render: (item) => ({
        href: tasksLink(item.id),
        title: sites.find((site) => site.id === item.website_id)?.name || t('task'),
        detail: <DateLabel value={item.created_at} />,
        status: item.state,
      }),
    },
  }
  const currentList = { ...lists[section], icon: sections.find(({ id }) => id === section).icon }

  return (
    <div className="workspace-details">
      <WorkspaceTools can={can} />
      {canEdit && (
        <section className="workspace-compose">
          <h2>{t('startWithPrompt')}</h2>
          <form className="workspace-command" onSubmit={openAssistant}>
            <textarea
              ref={composer}
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              maxLength={8000}
              rows={2}
              dir="auto"
              enterKeyHint="go"
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                  event.preventDefault()
                  if (selected && prompt.trim()) event.currentTarget.form?.requestSubmit()
                }
              }}
              aria-label={t('promptLabel')}
              placeholder={t('homePlaceholder')}
            />
            <div className="workspace-command-footer">
              {selected ? (
                <div className="workspace-command-site">
                  <MaterialSymbol name="language" size={18} />
                  <SitePicker
                    items={sites.filter((site) => site.active)}
                    value={selected.id}
                    onChange={(event) => dispatch(websiteSelected(event.target.value))}
                  />
                </div>
              ) : canManageSite ? (
                <Link className="workspace-command-link" href={routes.createWebsite}>
                  <MaterialSymbol name="power" size={18} />
                  {t('connectWebsite')}
                </Link>
              ) : (
                <span />
              )}
              <Button
                type="submit"
                aria-label={t('continueAssistant')}
                disabled={!selected || !prompt.trim()}
              >
                <span className="workspace-continue-long">{t('continueAssistant')}</span>
                <span className="workspace-continue-short">{t('nextStep')}</span>
                <MaterialSymbol name="arrow_forward" size={20} className="directional" />
              </Button>
            </div>
          </form>
        </section>
      )}
      {canEdit && (
        <section className="workspace-shortcuts">
          <h2>{t('quickActions')}</h2>
          <PromptSuggestions
            value={prompt}
            onSelect={(value) => {
              setPrompt(value)
              composer.current?.focus()
            }}
          />
        </section>
      )}
      <WorkspaceContext
        site={selected}
        models={models}
        canManageSite={canManageSite}
        canManageModels={can('manageWorkspace')}
        loading={websites.isLoading}
      />
      <WorkShelf list={currentList} options={sections} selected={section} select={setSection} />
    </div>
  )
}
*/

export default function DashboardPage() {
  const t = useTranslations('product')
  const { activeSite } = useWebsiteContext()

  return (
    <section className="workspace-home">
      <div className="workspace-intro">
        <h1>{t('workspaceHeadline')}</h1>
        <p>{t('workspaceDescription')}</p>
      </div>
      {activeSite && <ArcoStart key={activeSite.id} site={activeSite} />}
      <WorkspaceCards />
      {/* <DashboardDetails /> */}
    </section>
  )
}
