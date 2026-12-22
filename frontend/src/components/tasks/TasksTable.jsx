'use client'

import Link from 'next/link'
import { useTranslations } from 'next-intl'
import { useGetTaskQuery } from '@/api/taskApi'
import { Badge, DateLabel, Table } from '@/components/common'
import { tasksLink } from '@/constants/routes'
import { TaskProgress } from './TaskProgress'
import { useCopy } from '@/i18n/useCopy'

function TaskName({ row }) {
  const t = useTranslations('product')
  const { data } = useGetTaskQuery(row.id)
  return (
    <Link className="text-link task-title" href={tasksLink(row.id)} dir="auto">
      {data?.instruction || data?.result?.title || t('task')}
    </Link>
  )
}
function Progress({ row }) {
  const { data } = useGetTaskQuery(row.id)
  if (data?.result?.total_steps)
    return <TaskProgress completed={data.result.completed_steps} total={data.result.total_steps} />
  return <Badge>{row.state}</Badge>
}
function Result({ row }) {
  const t = useTranslations('product')
  const { data } = useGetTaskQuery(row.id)
  return data?.result?.remote_url ? (
    <a className="text-link" href={data.result.remote_url} target="_blank" rel="noreferrer">
      {t('openResult')}
    </a>
  ) : (
    <Link className="text-link" href={tasksLink(row.id)}>
      {t(row.state === 'waiting_for_approval' ? 'reviewTask' : 'openTask')}
    </Link>
  )
}

export function TasksTable({ rows, sites }) {
  const copy = useCopy()
  const t = useTranslations('product')
  return (
    <Table
      columns={[
        copy('task'),
        copy('website'),
        copy('status'),
        t('progress'),
        copy('created'),
        t('result'),
      ]}
      rows={rows}
      render={(item) => [
        <TaskName key="title" row={item} />,
        sites.find((site) => site.id === item.website_id)?.name || '—',
        <Badge key="state">{item.state}</Badge>,
        <Progress key="progress" row={item} />,
        <DateLabel key="date" value={item.created_at} />,
        <Result key="result" row={item} />,
      ]}
    />
  )
}
