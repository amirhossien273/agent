'use client'
import { useCopy } from '@/i18n/useCopy'

import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Feedback } from '@/components/common'
import { FormIssues } from '@/components/forms/FormIssues'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'

import { applyApiFieldErrors } from '@/utils/handleApiError'
import { brandProfileApi } from '@/api/brandProfileApi'
import { brandProfileSchema, brandFields } from '@/schemas/brandProfileSchema'

export default function BrandProfileForm({ id, profile }) {
  const copy = useCopy()

  const action = useAction()
  const mutate = useMutationDispatcher()
  const form = useForm({ resolver: zodResolver(brandProfileSchema), defaultValues: profile })
  const { register, handleSubmit, control } = form
  return (
    <form
      className="card form-width"
      onSubmit={handleSubmit((values) =>
        action.run(
          () => mutate(brandProfileApi.endpoints.saveBrandProfile, { id, body: values }),
          copy('brand_profile_saved'),
          (error) => applyApiFieldErrors(error, form),
        ),
      )}
    >
      <div className="form-grid">
        {brandFields.map((field) => (
          <label key={field}>
            {field.replaceAll('_', ' ')}
            {field === 'primary_language' ? (
              <select {...register(field)}>
                <option value="en">{copy('english')}</option>
                <option value="fa">فارسی</option>
              </select>
            ) : (
              <textarea dir="auto" rows={2} {...register(field)} />
            )}
          </label>
        ))}
      </div>
      <FormIssues control={control} />
      <Feedback action={action} />
      <div>
        <button className="primary" disabled={action.busy}>
          {copy('save_profile')}
        </button>
      </div>
    </form>
  )
}
