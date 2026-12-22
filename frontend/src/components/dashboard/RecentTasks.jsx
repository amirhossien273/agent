'use client'

import Link from 'next/link'
import { useTranslations } from 'next-intl'
import { ListChecks } from 'lucide-react'
import { Badge, DateLabel, Table, TaskLink } from '@/components/common'
import { routes } from '@/constants/routes'

export function RecentTasks({ rows }) {
  const t = useTranslations('dashboard')
  return (
    <section>
      <div className="section-title">
        <h2>{t('recent')}</h2>
        <Link className="text-link" href={routes.tasks}>
          {t('view')}
        </Link>
      </div>
      {rows.length ? (
        <Table
          columns={[t('task'), t('status'), t('created')]}
          rows={rows}
          render={(task) => [
            <TaskLink key="0" id={task.id} />,
            <Badge key="1">{task.state}</Badge>,
            <DateLabel key="2" value={task.created_at} />,
          ]}
        />
      ) : (
        <div className="card empty">
          <ListChecks size={25} />
          <p>{t('empty')}</p>
          <Link className="text-link" href={routes.chat}>
            {t('start')}
          </Link>
        </div>
      )}
    </section>
  )
}
