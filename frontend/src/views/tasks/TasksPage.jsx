'use client'

import { useState } from 'react'
import { useTranslations } from 'next-intl'
import { useCopy } from '@/i18n/useCopy'
import { useGetTasksQuery } from '@/api/taskApi'
import { useGetWebsitesQuery } from '@/api/websiteApi'
import { Header, Pager, State, SitePicker } from '@/components/common'
import { TasksTable } from '@/components/tasks/TasksTable'
import { taskStatuses } from '@/constants/statuses'
import { usePagination } from '@/hooks/usePagination'
import { useAppDispatch, useAppSelector } from '@/redux/hooks'
import { selectTaskStatusFilter } from '@/redux/selectors/taskSelectors'
import { statusFiltered } from '@/redux/slices/taskSlice'

export default function TasksPage() {
  const copy = useCopy()
  const t = useTranslations('product')
  const status = useTranslations('status')
  const state = useAppSelector(selectTaskStatusFilter)
  const dispatch = useAppDispatch()
  const [sort, setSort] = useState('newest')
  const [websiteId, setWebsiteId] = useState('')
  const { page, setPage, resetPage } = usePagination()
  const sites = useGetWebsitesQuery({ limit: 100 })
  const query = useGetTasksQuery(
    { page, sort, website_id: websiteId || undefined, state: state || undefined },
    { pollingInterval: 5000 },
  )
  return (
    <>
      <Header title={t('tasks')} description={t('tasksDescription')} />
      <div className="filters">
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
          {copy('website')}
          <SitePicker
            required={false}
            items={sites.data?.items || []}
            value={websiteId}
            onChange={(event) => {
              setWebsiteId(event.target.value)
              resetPage()
            }}
          />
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
        {(data) => <TasksTable rows={data.items} sites={sites.data?.items || []} />}
      </State>
      <Pager data={query.currentData} onPage={setPage} />
    </>
  )
}
