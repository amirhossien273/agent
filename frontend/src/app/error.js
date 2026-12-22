'use client'

import { useTranslations } from 'next-intl'
import { Button } from '@/components/ui/Button'

export default function ErrorBoundary({ reset }) {
  const t = useTranslations('common')
  return (
    <main className="page">
      <section className="card stack">
        <h1>{t('unexpected')}</h1>
        <div>
          <Button onClick={reset}>{t('retry')}</Button>
        </div>
      </section>
    </main>
  )
}
