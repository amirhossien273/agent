'use client'

import { useTranslations } from 'next-intl'
import { Badge } from '@/components/ui/Badge'

export function StatusBadge({ children }) {
  const t = useTranslations('status')
  const value = String(children ?? 'unknown')
  return (
    <Badge className={'badge-' + value}>
      {t.has(value) ? t(value) : value.replaceAll('_', ' ')}
    </Badge>
  )
}
