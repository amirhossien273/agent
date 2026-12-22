'use client'
import { useCopy } from '@/i18n/useCopy'

import DOMPurify from 'dompurify'

export function ContentPreview({ html, language, title, named, compact = false }) {
  const copy = useCopy()

  const content = DOMPurify.isSupported ? DOMPurify.sanitize(html || '') : ''
  return (
    <article className="card">
      {!compact && <h2>{named || copy('preview')}</h2>}
      {title && (
        <h3 className="content-document-title" dir="auto">
          {title}
        </h3>
      )}
      <div
        className="content-preview"
        dir={language === 'fa' ? 'rtl' : 'ltr'}
        dangerouslySetInnerHTML={{ __html: content }}
      />
    </article>
  )
}
