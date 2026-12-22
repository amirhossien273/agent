'use client'

import { PermissionGuard } from '@/guards/PermissionGuard'
import WebsiteWizard from '@/components/websites/WebsiteWizard'

export default function CreateWebsitePage() {
  return (
    <PermissionGuard permission="manageSites">
      <WebsiteWizard />
    </PermissionGuard>
  )
}
