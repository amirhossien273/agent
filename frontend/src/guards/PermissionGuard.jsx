'use client'

import { useTranslations } from 'next-intl'
import { usePermissions } from '@/hooks/usePermissions'
import { ErrorState } from '@/components/common/ErrorState'

export function PermissionGuard({ permission, children, hide = false }) {
  const { can } = usePermissions()
  const t = useTranslations('common')
  if (can(permission)) return children
  return hide ? null : <ErrorState>{t('accessDenied')}</ErrorState>
}
