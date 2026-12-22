'use client'

import { useTranslations } from 'next-intl'
import { AuthGuard } from '@/guards/AuthGuard'
import { Header } from '@/components/layout/Header'
import { Breadcrumb } from '@/components/layout/Breadcrumb'
import { useAppSelector } from '@/redux/hooks'
import { selectWorkspaceId } from '@/redux/selectors/authSelectors'

export function DashboardLayout({ children }) {
  const workspaceId = useAppSelector(selectWorkspaceId)
  const t = useTranslations('shell')
  return (
    <AuthGuard>
      <div className="shell">
        <a className="skip-link" href="#dashboard-content">
          {t('skip')}
        </a>
        <div className="main-shell">
          <Header />
          <main className="page" id="dashboard-content" key={workspaceId}>
            <Breadcrumb />
            {children}
          </main>
        </div>
      </div>
    </AuthGuard>
  )
}
