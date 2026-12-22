'use client'

import { useTranslations } from 'next-intl'
import { EmptyState } from './EmptyState'
import { ErrorState } from './ErrorState'
import { LoadingState } from './LoadingState'

export function QueryState({ query, children, empty }) {
  const t = useTranslations('common')
  if (query.isError) return <ErrorState error={query.error} />
  const data = Object.hasOwn(query, 'currentData') ? query.currentData : query.data
  if (data === undefined) return <LoadingState />
  if (empty !== false && (Array.isArray(data) ? !data.length : data?.items?.length === 0)) {
    return <EmptyState>{empty || t('empty')}</EmptyState>
  }
  return children(data)
}
