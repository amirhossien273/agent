'use client'
import { useCopy } from '@/i18n/useCopy'

import Link from 'next/link'
import { useParams } from 'next/navigation'
import { Header } from '@/components/common'
import { TaskPanel } from '@/components/tasks/TaskPanel'
import { routes } from '@/constants/routes'

export default function TaskDetailsPage() {
  const copy = useCopy()

  const { id } = useParams()
  return (
    <>
      <Header title={copy('task_details')}>
        <Link className="secondary" href={routes.tasks}>
          {copy('all_tasks')}
        </Link>
      </Header>
      <TaskPanel id={id} />
    </>
  )
}
