'use client'
import { useCopy } from '@/i18n/useCopy'

import { useGetMediaQuery } from '@/api/mediaApi'
import { useGetWebsitesQuery } from '@/api/websiteApi'
import { Header, Pager, State } from '@/components/common'
import { MediaGrid } from '@/components/media/MediaGrid'
import { MediaUploader } from '@/components/media/MediaUploader'
import { PermissionGuard } from '@/guards/PermissionGuard'
import { usePagination } from '@/hooks/usePagination'

export default function MediaLibraryPage() {
  const copy = useCopy()

  const { page, setPage } = usePagination()
  const sites = useGetWebsitesQuery({ limit: 100 })
  const query = useGetMediaQuery({ page })
  return (
    <>
      <Header
        title={copy('media_library')}
        description={copy('upload_generate_and_prepare_images_for_wordpress')}
      />
      <PermissionGuard permission="editContent" hide>
        <MediaUploader sites={sites.data?.items || []} />
      </PermissionGuard>
      <section className="section-space">
        <State query={query}>
          {(data) => <MediaGrid assets={data.items} sites={sites.data?.items || []} />}
        </State>
        <Pager data={query.currentData} onPage={setPage} />
      </section>
    </>
  )
}
