import Link from 'next/link'
import { routes } from '@/constants/routes'

export function WebsiteCard({ site }) {
  return (
    <div>
      <Link className="text-link" href={routes.websites + '/' + site.id}>
        {site.name}
      </Link>
      <div className="muted small" dir="ltr">
        {site.url}
      </div>
    </div>
  )
}
