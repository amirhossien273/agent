'use client'

import { useTranslations } from 'next-intl'
import { errorText } from '@/utils/handleApiError'

export function ErrorState({ error, children }) {
  const t = useTranslations('common')
  return (
    <p className="error" role="alert">
      {children || errorText(error, t('apiUnavailable'))}
    </p>
  )
}
