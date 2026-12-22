import Link from 'next/link'
import { getTranslations } from 'next-intl/server'
import { routes } from '@/constants/routes'

export default async function NotFound() {
  const t = await getTranslations('common')
  return (
    <main className="page">
      <section className="card stack">
        <h1>{t('unavailable')}</h1>
        <Link className="text-link" href={routes.dashboard}>
          {t('back')}
        </Link>
      </section>
    </main>
  )
}
