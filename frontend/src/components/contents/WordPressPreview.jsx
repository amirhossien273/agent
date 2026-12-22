'use client'

import { useTranslations } from 'next-intl'
import { useGetContentQuery } from '@/api/contentApi'
import { State } from '@/components/common'
import { ContentPreview } from '@/components/contents/ContentPreview'
import { useCopy } from '@/i18n/useCopy'
import { changedParagraphs } from '@/utils/contentText'

export function RevisionPreview({ item }) {
  const copy = useCopy()
  const t = useTranslations('product')
  const { document, language } = item
  const edit = document.wordpress_edit
  const { removed, added } = changedParagraphs(edit.before.html, document.html)
  const existingStatus = ['draft', 'publish', 'pending', 'private', 'future'].includes(
    edit.before.status,
  )
    ? edit.before.status
    : 'other'
  return (
    <section className="stack">
      <div className="review-context">
        <p className="small muted">
          {copy(edit.collection === 'pages' ? 'wordpress_page_preview' : 'wordpress_post_preview', {
            id: edit.remote_id,
          })}
        </p>
        <p dir="auto">
          <strong>{edit.before.title}</strong>
        </p>
        <p className="small muted">
          {t('reviewExistingStatus', { status: t('wpStatus_' + existingStatus) })}
        </p>
      </div>
      <div className="review-compare">
        <ContentPreview
          named={copy('before_wordpress_edit')}
          title={edit.before.title}
          html={edit.before.html}
          language={language}
        />
        <ContentPreview
          named={copy('proposed_wordpress_edit')}
          title={document.title || item.title}
          html={document.html}
          language={language}
        />
      </div>
      {(removed.length > 0 || added.length > 0 || document.title !== edit.before.title) && (
        <details className="inline-advanced">
          <summary>{t('changedSections')}</summary>
          {document.title !== edit.before.title && (
            <p dir="auto">
              <del>{edit.before.title}</del> <ins>{document.title}</ins>
            </p>
          )}
          <div className="review-compare">
            <div>
              <h3>{t('removed')}</h3>
              {removed.map((line, index) => (
                <p key={index} dir="auto">
                  <del>{line}</del>
                </p>
              ))}
            </div>
            <div>
              <h3>{t('added')}</h3>
              {added.map((line, index) => (
                <p key={index} dir="auto">
                  <ins>{line}</ins>
                </p>
              ))}
            </div>
          </div>
        </details>
      )}
      <details className="inline-advanced">
        <summary>{t('htmlView')}</summary>
        <div className="review-compare">
          <div>
            <h3>{copy('before_wordpress_edit')}</h3>
            <pre dir="ltr">{edit.before.html}</pre>
          </div>
          <div>
            <h3>{copy('proposed_wordpress_edit')}</h3>
            <pre dir="ltr">{edit.changes.content || edit.before.html}</pre>
          </div>
        </div>
      </details>
      {(edit.changes.excerpt != null || edit.seo.seo_title || edit.seo.meta_description) && (
        <dl className="card wizard-review">
          {edit.changes.excerpt != null && (
            <div>
              <dt>{copy('excerpt')}</dt>
              <dd dir="auto">{document.excerpt}</dd>
            </div>
          )}
          {edit.seo.seo_title && (
            <div>
              <dt>{copy('seo_title')}</dt>
              <dd dir="auto">{edit.seo.seo_title}</dd>
            </div>
          )}
          {edit.seo.meta_description && (
            <div>
              <dt>{copy('meta_description')}</dt>
              <dd dir="auto">{edit.seo.meta_description}</dd>
            </div>
          )}
        </dl>
      )}
    </section>
  )
}

export function WordPressPreview({ contentId }) {
  const query = useGetContentQuery(contentId)
  return (
    <State query={query}>
      {(item) =>
        item.document.wordpress_edit ? (
          <RevisionPreview item={item} />
        ) : (
          <ContentPreview title={item.title} html={item.document.html} language={item.language} />
        )
      }
    </State>
  )
}
