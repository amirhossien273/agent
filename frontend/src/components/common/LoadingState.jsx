'use client'

import { useTranslations } from 'next-intl'
import { Skeleton } from '@/components/ui/Skeleton'

export function LoadingState() {
  const t = useTranslations('common')
  return <Skeleton role="status" aria-label={t('loading')} />
}
