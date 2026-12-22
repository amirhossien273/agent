'use client'
import { useCopy } from '@/i18n/useCopy'

import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { workspaceApi, useGetTemplatesQuery } from '@/api/workspaceApi'
import { Feedback, Header, State } from '@/components/common'
import { FormIssues } from '@/components/forms/FormIssues'
import { Button } from '@/components/ui/Button'
import { PermissionGuard } from '@/guards/PermissionGuard'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { templateSchema } from '@/schemas/settingsSchema'
import { applyApiFieldErrors } from '@/utils/handleApiError'

export default function TemplatesPage() {
  const copy = useCopy()

  const query = useGetTemplatesQuery()
  const action = useAction()
  const mutate = useMutationDispatcher()
  const form = useForm({ resolver: zodResolver(templateSchema) })
  const { register, handleSubmit, reset, control } = form
  return (
    <>
      <Header
        title={copy('prompt_templates')}
        description={copy('save_reusable_instructions_for_the_agent')}
      />
      <div className="overview-grid">
        <PermissionGuard permission="editContent" hide>
          <form
            className="card"
            onSubmit={handleSubmit(async (values) => {
              if (
                await action.run(
                  () => mutate(workspaceApi.endpoints.createTemplate, values),
                  copy('template_saved'),
                  (error) => applyApiFieldErrors(error, form),
                )
              )
                reset()
            })}
          >
            <h2>{copy('new_template')}</h2>
            <label>
              {copy('name')}
              <input required {...register('name')} />
            </label>
            <label>
              {copy('instruction')}
              <textarea required dir="auto" {...register('body')} />
            </label>
            <FormIssues control={control} />
            <Feedback action={action} />
            <div>
              <Button disabled={action.busy}>{copy('save_template')}</Button>
            </div>
          </form>
        </PermissionGuard>
        <State query={query}>
          {(data) => (
            <div className="stack">
              {data.items.map((row) => (
                <article key={row.id} className="card">
                  <h2>{row.name}</h2>
                  <p className="preserve" dir="auto">
                    {row.body}
                  </p>
                </article>
              ))}
            </div>
          )}
        </State>
      </div>
    </>
  )
}
