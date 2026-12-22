'use client'

import { X } from 'lucide-react'
import { useTranslations } from 'next-intl'
import { useNotifications } from '@/hooks/useNotifications'

export function Notifications() {
  const { items, dismiss } = useNotifications()
  const t = useTranslations('common')
  return (
    <div className="toast-region" aria-live="polite">
      {items.map((item) => (
        <div className="toast" key={item.id} role="status">
          {item.message}
          <button type="button" aria-label={t('dismiss')} onClick={() => dismiss(item.id)}>
            <X size={17} />
          </button>
        </div>
      ))}
    </div>
  )
}
