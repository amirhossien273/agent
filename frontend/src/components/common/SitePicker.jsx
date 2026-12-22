'use client'

import { useTranslations } from 'next-intl'
import { Select } from '@/components/ui/Select'

export function SitePicker({ items = [], ...props }) {
  const t = useTranslations('common')
  return (
    <Select required aria-label={t('website')} {...props}>
      <option value="">{t('selectWebsite')}</option>
      {items.map((site) => (
        <option key={site.id} value={site.id}>
          {site.name}
        </option>
      ))}
    </Select>
  )
}
