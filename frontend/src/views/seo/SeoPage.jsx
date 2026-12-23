'use client'

import Link from 'next/link'
import { useCopy } from '@/i18n/useCopy'
import { Header } from '@/components/common'
import { useWebsiteContext } from '@/hooks/useWebsiteContext'
import { routes } from '@/constants/routes'
import { SeoAuditPanel } from './SeoAuditPanel'

export default function SeoPage() {
  const copy = useCopy()
  const { activeSite } = useWebsiteContext()

  return (
    <>
      <Header title={copy('seo_agent')} description={copy('seo_audit_description')} />
      {activeSite ? (
        <SeoAuditPanel key={activeSite.id} site={activeSite} />
      ) : (
        <div className="card stack">
          <p>{copy('seo_wizard_connect_site')}</p>
          <Link className="primary" href={routes.websites}>
            {copy('websites')}
          </Link>
        </div>
      )}
    </>
  )
}
