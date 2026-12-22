'use client'

import { useState } from 'react'
import Link from 'next/link'
import { useTranslations } from 'next-intl'
import { Copy, Pencil } from 'lucide-react'
import { useGetContentQuery } from '@/api/contentApi'
import { Feedback, State } from '@/components/common'
import { Button } from '@/components/ui/Button'
import { useAction } from '@/hooks/useAction'
import { usePermissions } from '@/hooks/usePermissions'
import { routes } from '@/constants/routes'
import { plainContent } from '@/utils/contentText'
import { ContentPreview } from './ContentPreview'
import ContentEditor from './ContentEditor'
import { RevisionPreview } from './WordPressPreview'

function Artifact({ item, onRequestChanges, onEditingChange }) {
  const [editing, setEditing] = useState(false)
  function changeEditing(value) {
    setEditing(value)
    onEditingChange?.(item.id, value)
  }
  const { can } = usePermissions()
  const t = useTranslations('product')
  const action = useAction()
  const revision = Boolean(item.document.wordpress_edit)
  const plain = plainContent(item.document.html)
  const wordCount = plain.split(/\s+/u).filter(Boolean).length
  return (
    <article className="stack">
      {revision ? (
        <RevisionPreview item={item} />
      ) : editing ? (
        <ContentEditor item={item} embedded onSaved={() => changeEditing(false)} />
      ) : (
        <ContentPreview
          compact
          html={item.document.html}
          title={item.title}
          language={item.language}
        />
      )}
      <div className="artifact-controls">
        {!editing && !revision && can('editContent') && (
          <Button type="button" variant="secondary" onClick={() => changeEditing(true)}>
            <Pencil size={15} aria-hidden />
            {t('editDraft')}
          </Button>
        )}
        {editing && (
          <Button type="button" variant="secondary" onClick={() => changeEditing(false)}>
            {t('preview')}
          </Button>
        )}
        {!editing && (
          <>
            <Button
              type="button"
              variant="secondary"
              disabled={!plain}
              onClick={() => action.run(() => navigator.clipboard.writeText(plain), t('copied'))}
            >
              <Copy size={15} aria-hidden />
              {t('copyText')}
            </Button>
            {onRequestChanges && can('editContent') && (
              <Button type="button" variant="secondary" onClick={() => onRequestChanges(item)}>
                {t('requestChanges')}
              </Button>
            )}
            <Link className="text-link small" href={routes.contents + '/' + item.id}>
              {t('openContent')}
            </Link>
            <span className="muted small">{t('wordTotal', { count: wordCount })}</span>
          </>
        )}
      </div>
      <Feedback action={action} />
    </article>
  )
}

export function ContentArtifact({ id, onRequestChanges, onEditingChange }) {
  const query = useGetContentQuery(id)
  return (
    <State query={query}>
      {(item) => (
        <Artifact
          key={item.id}
          item={item}
          onRequestChanges={onRequestChanges}
          onEditingChange={onEditingChange}
        />
      )}
    </State>
  )
}
