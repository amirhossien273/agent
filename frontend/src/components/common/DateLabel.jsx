'use client'

import { useLocale } from 'next-intl'
import { formatDate } from '@/utils/formatDate'

export function DateLabel({ value }) {
  const locale = useLocale()
  return value ? (
    <time dateTime={value} suppressHydrationWarning>
      {formatDate(value, locale)}
    </time>
  ) : (
    <span>—</span>
  )
}
