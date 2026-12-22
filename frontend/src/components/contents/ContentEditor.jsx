'use client'

import { useEffect, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import { useTranslations } from 'next-intl'
import { useForm, useWatch } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import DOMPurify from 'dompurify'
import { Copy, FileCode2 } from 'lucide-react'
import { Badge, Feedback, Header } from '@/components/common'
import { FormIssues } from '@/components/forms/FormIssues'
import { Button } from '@/components/ui/Button'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { useUnsavedChanges } from '@/hooks/useUnsavedChanges'
import { usePermissions } from '@/hooks/usePermissions'
import { tasksLink } from '@/constants/routes'
import { requestKey } from '@/utils/validators'
import { applyApiFieldErrors } from '@/utils/handleApiError'
import { contentApi, useGetContentVersionsQuery } from '@/api/contentApi'
import { contentEditSchema } from '@/schemas/contentSchema'
import { ContentPreview } from './ContentPreview'
import { plainContent } from '@/utils/contentText'
import { useCopy } from '@/i18n/useCopy'

const fields = ['title', 'slug', 'excerpt', 'html', 'seo_title', 'meta_description']
const contentValues = (document) =>
  Object.fromEntries(fields.map((key) => [key, document[key] || '']))

function EditableBody({ html, onChange, label, readOnly }) {
  const editor = useRef(null)
  useEffect(() => {
    if (editor.current && editor.current.innerHTML !== html) {
      editor.current.innerHTML = DOMPurify.sanitize(html)
    }
  }, [html])
  return (
    <div
      className="editable-body"
      ref={editor}
      dir="auto"
      role="textbox"
      aria-label={label}
      aria-multiline="true"
      aria-readonly={readOnly}
      contentEditable={readOnly ? false : 'plaintext-only'}
      tabIndex={0}
      onInput={(event) => onChange(event.currentTarget.innerHTML)}
    />
  )
}

export default function ContentEditor({ item, embedded = false, onSaved }) {
  const copy = useCopy()
  const t = useTranslations('product')
  const action = useAction()
  const mutate = useMutationDispatcher()
  const router = useRouter()
  const { can } = usePermissions()
  const [collection, setCollection] = useState(
    item.remote_kind || (item.kind === 'article' ? 'posts' : 'pages'),
  )
  const [publishAt, setPublishAt] = useState('')
  const [version, setVersion] = useState('')
  const [htmlMode, setHtmlMode] = useState(false)
  const versions = useGetContentVersionsQuery(item.id)
  const form = useForm({
    resolver: zodResolver(contentEditSchema),
    defaultValues: contentValues(item.document),
  })
  const {
    register,
    handleSubmit,
    control,
    reset,
    setValue,
    formState: { isDirty },
  } = form
  const html = useWatch({ control, name: 'html' })
  const title = useWatch({ control, name: 'title' })
  useUnsavedChanges(isDirty)
  const plain = plainContent(html)
  const words = plain.trim().split(/\s+/u).filter(Boolean).length
  async function save(values) {
    const response = await action.run(
      () => mutate(contentApi.endpoints.updateContent, { id: item.id, body: values }),
      copy('content_version_saved'),
      (error) => applyApiFieldErrors(error, form),
    )
    if (response) {
      reset(contentValues(response.document))
      onSaved?.()
    }
  }
  async function send(operation) {
    const response = await action.run(() =>
      mutate(contentApi.endpoints.queueContentOperation, {
        id: item.id,
        operation,
        body: {
          collection,
          ...(publishAt && operation === 'publish'
            ? { publish_at: new Date(publishAt).toISOString() }
            : {}),
        },
        key: requestKey(),
      }),
    )
    if (response) router.push(tasksLink(response.id))
  }
  const analysis = item.document.analysis
  const synchronized = item.remote_version === versions.data?.[0]?.version
  const editable = can('editContent')
  return (
    <>
      {!embedded && (
        <Header
          title={item.title}
          description={
            item.remote_url ? copy('linked_wordpress_content') : copy('local_content_preview')
          }
        >
          <Badge>{item.status}</Badge>
        </Header>
      )}
      <Feedback action={action} />
      <div className={embedded ? 'stack compact-editor' : 'editor-grid'}>
        <form className="card" onSubmit={handleSubmit(save)}>
          {!embedded && <h2>{copy('edit_content')}</h2>}
          <fieldset disabled={!editable} className="stack">
            <label>
              {copy('title')}
              <input required dir="auto" {...register('title')} />
            </label>
            <div className="split">
              <strong className="small">{t('body')}</strong>
              <Button
                variant="secondary"
                type="button"
                aria-pressed={htmlMode}
                onClick={() => setHtmlMode(!htmlMode)}
              >
                <FileCode2 size={16} aria-hidden />
                {htmlMode ? t('visualEdit') : t('htmlView')}
              </Button>
            </div>
            {htmlMode ? (
              <textarea
                className="code-input"
                aria-label={t('htmlView')}
                dir="ltr"
                {...register('html')}
              />
            ) : (
              <EditableBody
                html={html}
                label={t('body')}
                readOnly={!editable}
                onChange={(value) =>
                  setValue('html', value, { shouldDirty: true, shouldValidate: true })
                }
              />
            )}
            <details className="inline-advanced">
              <summary>{t('seoAndMetadata')}</summary>
              <label>
                {copy('slug')}
                <input dir="ltr" {...register('slug')} />
              </label>
              <label>
                {copy('excerpt')}
                <textarea dir="auto" {...register('excerpt')} />
              </label>
              <label>
                {copy('seo_title')}
                <input dir="auto" {...register('seo_title')} />
              </label>
              <label>
                {copy('meta_description')}
                <textarea dir="auto" {...register('meta_description')} />
              </label>
            </details>
          </fieldset>
          <FormIssues control={control} />
          <div className="actions">
            {editable && <Button disabled={action.busy || !isDirty}>{t('saveDraft')}</Button>}
            <Button
              type="button"
              variant="secondary"
              disabled={!plain}
              onClick={() => action.run(() => navigator.clipboard.writeText(plain), t('copied'))}
            >
              <Copy size={16} aria-hidden />
              {t('copyText')}
            </Button>
            <span className="muted small">{t('wordTotal', { count: words })}</span>
          </div>
        </form>
        <div className="stack">
          {!embedded && <ContentPreview html={html} title={title} language={item.language} />}
          <details className="card stack">
            <summary>{copy('wordpress')}</summary>
            <p>
              {copy('seo_synchronization')} <Badge>{item.seo_sync}</Badge>
            </p>
            {analysis && (
              <p>
                {copy('seo_score')} <strong>{analysis.score}/100</strong>
              </p>
            )}
            {item.remote_id && !synchronized && editable && (
              <Button
                type="button"
                variant="secondary"
                disabled={action.busy || isDirty}
                onClick={() => send('sync')}
              >
                {copy('request_wordpress_draft_update')}
              </Button>
            )}
            {isDirty && (
              <p className="muted small">
                {copy('save_your_changes_before_requesting_a_wordpress_operation')}
              </p>
            )}
            {item.remote_id ? (
              <>
                {can('reviewTasks') && (
                  <label>
                    {copy('schedule_for')}
                    <input
                      type="datetime-local"
                      value={publishAt}
                      onChange={(event) => setPublishAt(event.target.value)}
                    />
                  </label>
                )}
                <div className="actions">
                  {can('reviewTasks') && (
                    <Button
                      type="button"
                      variant="secondary"
                      disabled={action.busy || isDirty || !synchronized}
                      onClick={() => send('publish')}
                    >
                      {publishAt ? copy('request_schedule') : copy('request_publication')}
                    </Button>
                  )}
                  {item.remote_url && (
                    <a
                      className="text-link"
                      href={item.remote_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {copy('open_wordpress')}
                    </a>
                  )}
                </div>
              </>
            ) : (
              editable && (
                <>
                  <label>
                    {copy('wordpress_type')}
                    <select
                      value={collection}
                      onChange={(event) => setCollection(event.target.value)}
                    >
                      <option value="posts">{copy('post')}</option>
                      <option value="pages">{copy('page')}</option>
                    </select>
                  </label>
                  <Button
                    type="button"
                    variant="secondary"
                    disabled={action.busy || isDirty}
                    onClick={() => send('sync')}
                  >
                    {copy('request_wordpress_draft')}
                  </Button>
                </>
              )
            )}
          </details>
          <details className="card stack">
            <summary>{copy('version_history')}</summary>
            <label>
              {copy('version')}
              <select value={version} onChange={(event) => setVersion(event.target.value)}>
                <option value="">{copy('select_a_saved_version')}</option>
                {versions.data?.map((row) => (
                  <option key={row.id} value={row.id}>
                    {copy('version')} {row.version}
                  </option>
                ))}
              </select>
            </label>
            <Button
              type="button"
              variant="secondary"
              disabled={!version || !editable}
              onClick={() => {
                const selected = versions.data?.find((row) => row.id === version)
                if (selected) reset(contentValues(selected.document), { keepDefaultValues: true })
              }}
            >
              {copy('load_into_editor')}
            </Button>
          </details>
        </div>
      </div>
    </>
  )
}
