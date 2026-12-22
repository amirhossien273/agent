'use client'

import { useParams } from 'next/navigation'

import { State } from '@/components/common'

import { PermissionGuard } from '@/guards/PermissionGuard'

import { useGetWebsiteQuery } from '@/api/websiteApi'

import WebsiteForm from '@/components/forms/WebsiteForm'

export default function EditWebsitePage() {
  const { id } = useParams()
  const query = useGetWebsiteQuery(id)
  return (
    <PermissionGuard permission="manageSites">
      <State query={query}>{(site) => <WebsiteForm key={site.id} site={site} />}</State>
    </PermissionGuard>
  )
}
