'use client'
import { useCopy } from '@/i18n/useCopy'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { mediaApi } from '@/api/mediaApi'
import { taskApi } from '@/api/taskApi'
import { ImagePreview } from './ImagePreview'
import { Feedback, SitePicker } from '@/components/common'
import { Button } from '@/components/ui/Button'
import { FormIssues } from '@/components/forms/FormIssues'
import { tasksLink } from '@/constants/routes'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { usePermissions } from '@/hooks/usePermissions'
import { metadataSchema } from '@/schemas/mediaSchema'
import { applyApiFieldErrors } from '@/utils/handleApiError'
import { requestKey } from '@/utils/validators'

function Asset({ asset, sites }) {
  const copy = useCopy()

  const form = useForm({ resolver: zodResolver(metadataSchema), defaultValues: asset })
  const { register, handleSubmit, control, reset } = form
  const [id, setId] = useState(asset.website_id || '')
  const action = useAction()
  const mutate = useMutationDispatcher()
  const { can } = usePermissions()
  const router = useRouter()
  async function upload() {
    const task = await action.run(() =>
      mutate(taskApi.endpoints.enqueueTask, {
        body: { website_id: id, action: 'upload_media', parameters: { media_id: asset.id } },
        key: requestKey(),
      }),
    )
    if (task) router.push(tasksLink(task.id))
  }
  return (
    <article className="card media-card">
      <ImagePreview asset={asset} />
      <h3 dir="auto">{asset.title || asset.filename}</h3>
      <span className="muted small">
        {asset.width} × {asset.height} · {Math.ceil(asset.size / 1024)}
        {copy('kb')}
      </span>
      {can('editContent') && (
        <details>
          <summary>{copy('edit_metadata')}</summary>
          <form
            onSubmit={handleSubmit(async (values) => {
              if (
                await action.run(
                  () => mutate(mediaApi.endpoints.updateMedia, { id: asset.id, body: values }),
                  copy('media_saved'),
                  (error) => applyApiFieldErrors(error, form),
                )
              )
                reset(values)
            })}
          >
            <label>
              {copy('title')}
              <input dir="auto" {...register('title')} />
            </label>
            <label>
              {copy('alt_text')}
              <input dir="auto" {...register('alt_text')} />
            </label>
            <label>
              {copy('caption')}
              <input dir="auto" {...register('caption')} />
            </label>
            <label>
              {copy('description')}
              <textarea dir="auto" {...register('description')} />
            </label>
            <FormIssues control={control} />
            <Button variant="secondary" disabled={action.busy}>
              {copy('save_metadata')}
            </Button>
          </form>
        </details>
      )}
      {asset.remote_id ? (
        <p className="muted small">
          {copy('wordpress_media_id')}
          {asset.remote_id}
        </p>
      ) : (
        can('editContent') && (
          <>
            <label>
              {copy('wordpress_website')}
              <SitePicker
                items={sites}
                value={id}
                disabled={!!asset.website_id}
                onChange={(event) => setId(event.target.value)}
              />
            </label>
            <Button variant="secondary" disabled={!id || action.busy} onClick={upload}>
              {copy('request_wordpress_upload')}
            </Button>
          </>
        )
      )}
      <Feedback action={action} />
    </article>
  )
}

export function MediaGrid({ assets, sites }) {
  return (
    <div className="media-grid">
      {assets.map((asset) => (
        <Asset key={asset.id} asset={asset} sites={sites} />
      ))}
    </div>
  )
}
