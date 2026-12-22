'use client'

import { useGetMediaFileQuery } from '@/api/mediaApi'
import { useCopy } from '@/i18n/useCopy'

export function ImagePreview({ asset }) {
  const copy = useCopy()

  const { currentData, isError } = useGetMediaFileQuery(asset.id)
  return currentData ? (
    <img src={currentData} loading="lazy" alt={asset.alt_text} />
  ) : (
    <div className="media-placeholder">
      {isError ? copy('image_unavailable') : copy('loading_image')}
    </div>
  )
}
