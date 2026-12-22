import Link from 'next/link'
import { tasksLink } from '@/constants/routes'

export function TaskLink({ id, children }) {
  return (
    <Link className="text-link" href={tasksLink(id)}>
      {children || id.slice(0, 8)}
    </Link>
  )
}
