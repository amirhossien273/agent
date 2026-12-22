'use client'
import { useCopy } from '@/i18n/useCopy'

import { useRouter } from 'next/navigation'
import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { mediaApi } from '@/api/mediaApi'
import { Feedback, SitePicker } from '@/components/common'
import { Button } from '@/components/ui/Button'
import { FormIssues } from '@/components/forms/FormIssues'
import { tasksLink } from '@/constants/routes'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { generateImageSchema, uploadImageSchema } from '@/schemas/mediaSchema'
import { applyApiFieldErrors } from '@/utils/handleApiError'
import { requestKey } from '@/utils/validators'

export function MediaUploader({ sites }) {
  const copy = useCopy()

  const uploadAction = useAction()
  const generateAction = useAction()
  const mutate = useMutationDispatcher()
  const router = useRouter()
  const upload = useForm({
    resolver: zodResolver(uploadImageSchema),
    defaultValues: { website_id: '' },
  })
  const generate = useForm({
    resolver: zodResolver(generateImageSchema),
    defaultValues: { website_id: '', prompt: '', alt_text: '' },
  })

  return (
    <div className="overview-grid">
      <form
        className="card"
        onSubmit={upload.handleSubmit(async (values, event) => {
          const element = event?.target
          const body = new FormData()
          body.append('file', values.file)
          if (values.website_id) body.append('website_id', values.website_id)
          if (
            await uploadAction.run(
              () => mutate(mediaApi.endpoints.uploadMedia, body),
              copy('image_uploaded'),
              (error) => applyApiFieldErrors(error, upload),
            )
          ) {
            element?.reset()
            upload.reset()
          }
        })}
      >
        <h2>{copy('upload_image')}</h2>
        <label>
          {copy('image_file')}
          <input
            name="file"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            required
            onChange={(event) =>
              upload.setValue('file', event.target.files?.[0], {
                shouldValidate: upload.formState.isSubmitted,
              })
            }
          />
        </label>
        <label>
          {copy('website_optional')}
          <select {...upload.register('website_id')}>
            <option value="">{copy('workspace_library')}</option>
            {sites.map((row) => (
              <option key={row.id} value={row.id}>
                {row.name}
              </option>
            ))}
          </select>
        </label>
        <FormIssues control={upload.control} />
        <Feedback action={uploadAction} />
        <div>
          <Button disabled={uploadAction.busy}>{copy('upload')}</Button>
        </div>
      </form>
      <form
        className="card"
        onSubmit={generate.handleSubmit(async (body) => {
          const task = await generateAction.run(
            () => mutate(mediaApi.endpoints.generateMedia, { body, key: requestKey() }),
            null,
            (error) => applyApiFieldErrors(error, generate),
          )
          if (task) router.push(tasksLink(task.id))
        })}
      >
        <h2>{copy('generate_image')}</h2>
        <label>
          {copy('website')}
          <SitePicker items={sites} {...generate.register('website_id')} />
        </label>
        <label>
          {copy('image_prompt')}
          <textarea dir="auto" required maxLength={4000} {...generate.register('prompt')} />
        </label>
        <label>
          {copy('alt_text')}
          <input dir="auto" maxLength={250} {...generate.register('alt_text')} />
        </label>
        <FormIssues control={generate.control} />
        <Feedback action={generateAction} />
        <div>
          <Button disabled={generateAction.busy}>{copy('generate_image')}</Button>
        </div>
      </form>
    </div>
  )
}
