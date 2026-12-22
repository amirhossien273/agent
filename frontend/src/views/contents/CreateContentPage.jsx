'use client'

import Link from 'next/link'
import { useTranslations } from 'next-intl'
import { Sparkles } from 'lucide-react'
import { Header, State } from '@/components/common'
import { PermissionGuard } from '@/guards/PermissionGuard'
import { useGetWebsitesQuery } from '@/api/websiteApi'
import ContentForm from '@/components/forms/ContentForm'
import { routes } from '@/constants/routes'

export default function CreateContentPage() {
  const t = useTranslations('product')
  const sites = useGetWebsitesQuery({ limit: 100 })
  return (
    <section className="wizard">
      <Header title={t('guidedContent')}>
        <Link className="secondary" href={routes.chat}>
          <Sparkles size={16} aria-hidden />
          {t('quickMode')}
        </Link>
      </Header>
      <PermissionGuard permission="editContent">
        <State query={sites} empty={false}>
          {(data) => <ContentForm sites={data.items} />}
        </State>
      </PermissionGuard>
    </section>
  )
}
