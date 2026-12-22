'use client'

import { useState } from 'react'
import { useTranslations } from 'next-intl'
import { ExternalLink, FileText, Pencil, Plus } from 'lucide-react'
import { Badge, Pager, State } from '@/components/common'
import { SearchInput } from '@/components/common/SearchInput'
import { ContentPreview } from '@/components/contents/ContentPreview'
import { Button } from '@/components/ui/Button'
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogTitle,
} from '@/components/ui/Dialog'
import { useWebsiteCollectionSearch } from '@/hooks/useWebsiteCollectionSearch'
import { usePermissions } from '@/hooks/usePermissions'
import { useCopy } from '@/i18n/useCopy'
import { plainContent } from '@/utils/contentText'

const titleOf = (item) =>
  plainContent(item.title?.rendered) || item.name || item.slug || '#' + item.id

export default function RemoteCollection({ site, collection, onStart }) {
  const t = useTranslations('product')
  const copy = useCopy()
  const { can } = usePermissions()
  const { search, setSearch, query, setPage } = useWebsiteCollectionSearch(site.id, collection)
  const [preview, setPreview] = useState(null)
  const isContent = ['posts', 'pages'].includes(collection)
  const kind = copy(collection === 'pages' ? 'page' : 'post')
  function editLink(id) {
    return (
      site.url.replace(/\/$/, '') +
      '/wp-admin/post.php?post=' +
      encodeURIComponent(id) +
      '&action=edit'
    )
  }
  function edit(item) {
    onStart(t('requestRemoteEdit', { kind, title: titleOf(item), id: item.id }))
  }
  return (
    <section className="stack">
      <div className="split filters">
        <SearchInput label={t('searchWordPress')} value={search} onChange={setSearch} />
        {isContent && can('editContent') && (
          <Button
            type="button"
            variant="secondary"
            onClick={() => onStart(t('createInCollection', { kind }))}
          >
            <Plus size={16} aria-hidden />
            {t('createForSite')}
          </Button>
        )}
      </div>
      <State query={query}>
        {(data) => (
          <div className="list-surface">
            {data.items.map((item) => (
              <div className="work-row remote-row" key={item.id}>
                <span className="glyph">
                  <FileText size={16} aria-hidden />
                </span>
                <span className="row-core">
                  <strong className="row-title" dir="auto">
                    {titleOf(item)}
                  </strong>
                  {item.slug && (
                    <span className="row-secondary machine-text" dir="ltr">
                      {item.slug}
                    </span>
                  )}
                </span>
                {item.status && <Badge>{item.status}</Badge>}
                {isContent && (
                  <div className="actions">
                    {item.content?.rendered && (
                      <Button type="button" variant="secondary" onClick={() => setPreview(item)}>
                        {t('preview')}
                      </Button>
                    )}
                    {can('editContent') && (
                      <Button type="button" variant="secondary" onClick={() => edit(item)}>
                        <Pencil size={15} aria-hidden />
                        {t('editWithAI')}
                      </Button>
                    )}
                    <a
                      className="icon"
                      aria-label={copy('edit_in_wordpress')}
                      title={copy('edit_in_wordpress')}
                      href={editLink(item.id)}
                      target="_blank"
                      rel="noreferrer"
                    >
                      <ExternalLink size={16} aria-hidden />
                    </a>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </State>
      <Pager data={query.data && { ...query.data, limit: query.data.per_page }} onPage={setPage} />
      <Dialog
        open={Boolean(preview)}
        onOpenChange={(open) => {
          if (!open) setPreview(null)
        }}
      >
        {preview && (
          <DialogContent>
            <DialogTitle className="sr-only">{t('remotePreview')}</DialogTitle>
            <DialogDescription className="sr-only">{titleOf(preview)}</DialogDescription>
            <ContentPreview
              title={titleOf(preview)}
              html={preview.content.rendered}
              language={site.language}
            />
            <div className="actions mt-3">
              <DialogClose asChild>
                <Button type="button" variant="secondary">
                  {t('close')}
                </Button>
              </DialogClose>
              {can('editContent') && (
                <Button type="button" onClick={() => edit(preview)}>
                  {t('editWithAI')}
                </Button>
              )}
            </div>
          </DialogContent>
        )}
      </Dialog>
    </section>
  )
}
