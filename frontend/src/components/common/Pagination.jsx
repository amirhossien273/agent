'use client'

import { ArrowLeft, ArrowRight } from 'lucide-react'
import { useLocale, useTranslations } from 'next-intl'
import { Button } from '@/components/ui/Button'

export function Pagination({ data, onPage }) {
  const locale = useLocale()
  const t = useTranslations('common')
  if (!data || !data.limit || data.total <= data.limit) return null
  const Back = locale === 'fa' ? ArrowRight : ArrowLeft
  const Forward = locale === 'fa' ? ArrowLeft : ArrowRight
  return (
    <div className="actions pager">
      <Button
        variant="secondary"
        disabled={data.page <= 1}
        onClick={() => onPage(data.page - 1)}
        aria-label={t('previous')}
      >
        <Back size={16} />
      </Button>
      <span>{t('page', { page: data.page, total: Math.ceil(data.total / data.limit) })}</span>
      <Button
        variant="secondary"
        disabled={data.page * data.limit >= data.total}
        onClick={() => onPage(data.page + 1)}
        aria-label={t('next')}
      >
        <Forward size={16} />
      </Button>
    </div>
  )
}
