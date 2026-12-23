'use client'

import { useState } from 'react'
import Link from 'next/link'
import Image from 'next/image'
import { useTranslations } from 'next-intl'
import { characterName } from '@/config/agentCharacters'
import { useCopy } from '@/i18n/useCopy'
import { useGetTasksQuery } from '@/api/taskApi'
import { useWebsiteContext } from '@/hooks/useWebsiteContext'
import { routes } from '@/constants/routes'
import { Pager, State } from '@/components/common'
import { TasksTable } from '@/components/tasks/TasksTable'
import { taskStatuses } from '@/constants/statuses'
import { usePagination } from '@/hooks/usePagination'
import { useAppDispatch, useAppSelector } from '@/redux/hooks'
import { selectTaskStatusFilter } from '@/redux/selectors/taskSelectors'
import { statusFiltered } from '@/redux/slices/taskSlice'

function TasksForSite({ site }) {
  const copy = useCopy()
  const t = useTranslations('product')
  const status = useTranslations('status')
  const state = useAppSelector(selectTaskStatusFilter)
  const dispatch = useAppDispatch()
  const [sort, setSort] = useState('newest')
  const [agentKind, setAgentKind] = useState('')
  const { page, setPage, resetPage } = usePagination()
  const query = useGetTasksQuery(
    {
      page,
      sort,
      website_id: site.id,
      state: state || undefined,
      agent_kind: agentKind || undefined,
    },
    { pollingInterval: 5000 },
  )
  return (
    <>
      <div className="filters">
        <label>
          {copy('task_agent_filter')}
          <select
            value={agentKind}
            onChange={(event) => {
              setAgentKind(event.target.value)
              resetPage()
            }}
          >
            <option value="">{copy('all_agents')}</option>
            <option value="content">
              {characterName(t, 'assistant')} · {t('assistant')}
            </option>
            <option value="seo">
              {characterName(t, 'seoAgent')} · {copy('seo_agent')}
            </option>
            <option value="growth">
              {characterName(t, 'growthAgent')} · {copy('growth_agent')}
            </option>
            <option value="strategy">
              {characterName(t, 'strategyAgent')} · {copy('strategy_agent')}
            </option>
            <option value="workflow">
              {characterName(t, 'workflowAgent')} · {copy('workflow_agent')}
            </option>
            <option value="unassigned">{copy('task_no_agent')}</option>
          </select>
        </label>
        <label>
          {copy('status')}
          <select
            value={state}
            onChange={(event) => {
              dispatch(statusFiltered(event.target.value))
              resetPage()
            }}
          >
            <option value="">{copy('all_statuses')}</option>
            {taskStatuses.map((item) => (
              <option key={item} value={item}>
                {status.has(item) ? status(item) : item}
              </option>
            ))}
          </select>
        </label>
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
            <option value="oldest">{copy('oldest')}</option>
          </select>
        </label>
      </div>
      <State query={query} empty={t('emptyTasks')}>
        {(data) => <TasksTable rows={data.items} sites={[site]} />}
      </State>
      <Pager data={query.currentData} onPage={setPage} />
    </>
  )
}

export default function TasksPage() {
  const copy = useCopy()
  const t = useTranslations('product')
  const { activeSite } = useWebsiteContext()
  return (
    <>
      <div className="page-heading">
        <div className="agent-heading">
          <Image
            src="/illustrations/team/tasks.svg"
            alt=""
            width={84}
            height={84}
            unoptimized
            className="agent-avatar"
          />
          <div>
            <h1>
              {activeSite
                ? t('tasksForSite', { site: activeSite.name || activeSite.url || '' })
                : t('tasks')}
            </h1>
            <p className="muted">{t('tasksDescription')}</p>
          </div>
        </div>
      </div>
      {activeSite ? (
        <TasksForSite key={activeSite.id} site={activeSite} />
      ) : (
        <div className="card stack">
          <p>{copy('seo_wizard_connect_site')}</p>
          <Link href={routes.websites}>{copy('websites')}</Link>
        </div>
      )}
    </>
  )
}
