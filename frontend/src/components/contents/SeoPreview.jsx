import { useCopy } from '@/i18n/useCopy'
export function SeoPreview({ document }) {
  const copy = useCopy()

  return (
    <div>
      <strong>{copy('seo_title')}</strong>
      <p dir="auto">{document.seo_title || '—'}</p>
      <strong>{copy('meta_description')}</strong>
      <p dir="auto">{document.meta_description || '—'}</p>
    </div>
  )
}
