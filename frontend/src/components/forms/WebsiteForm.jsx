'use client'
import { useCopy } from '@/i18n/useCopy'

import Link from 'next/link'
import { useRouter } from 'next/navigation'

import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Feedback, Header } from '@/components/common'
import { FormIssues } from '@/components/forms/FormIssues'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { useUnsavedChanges } from '@/hooks/useUnsavedChanges'

import { commaList } from '@/utils/validators'
import { applyApiFieldErrors } from '@/utils/handleApiError'

import { websiteApi } from '@/api/websiteApi'
import { useGetAiModelsQuery } from '@/api/aiModelApi'
import { createWebsiteSchema, editWebsiteSchema, websiteTypes } from '@/schemas/websiteSchema'

export default function WebsiteForm({ site }) {
  const copy = useCopy()

  const action = useAction()
  const mutate = useMutationDispatcher()
  const navigate = useRouter().push
  const providers = useGetAiModelsQuery()
  const form = useForm({
    resolver: zodResolver(site ? editWebsiteSchema : createWebsiteSchema),
    defaultValues: site
      ? {
          ...site,
          username: '',
          application_password: '',
          blocked_tools: site.restrictions?.blocked_tools?.join(', ') || '',
        }
      : {
          name: '',
          url: '',
          username: '',
          application_password: '',
          language: 'en',
          timezone: 'UTC',
          website_type: 'blog',
          default_status: 'draft',
          active: true,
        },
  })
  const {
    register,
    handleSubmit,
    control,
    reset,
    formState: { isDirty },
  } = form
  useUnsavedChanges(isDirty)
  async function submit(data) {
    const {
      name,
      url,
      username,
      application_password,
      language,
      timezone,
      website_type,
      default_status,
      provider_id,
      active,
      blocked_tools,
    } = data
    const payload = {
      name,
      url,
      language,
      timezone,
      website_type,
      default_status,
      provider_id: provider_id || null,
      active,
      blocked_tools: commaList(blocked_tools),
      ...(username || application_password ? { username, application_password } : {}),
    }
    const response = await action.run(
      () =>
        site
          ? mutate(websiteApi.endpoints.updateWebsite, { id: site.id, body: payload })
          : mutate(websiteApi.endpoints.createWebsite, payload),
      null,
      (error) => applyApiFieldErrors(error, form),
    )
    if (response) {
      reset(data)
      navigate('/websites/' + response.id)
    }
  }
  return (
    <>
      <Header
        title={site ? copy('edit_website') : copy('add_website')}
        description={copy('use_a_wordpress_application_password_for_the_rest_connection')}
      />
      <form className="card form-width" onSubmit={handleSubmit(submit)}>
        <div className="form-grid">
          <label>
            {copy('website_name')}
            <input required maxLength={160} {...register('name')} />
          </label>
          <label>
            {copy('canonical_https_url')}
            <input
              required
              type="url"
              readOnly={!!site}
              placeholder="https://example.com"
              dir="ltr"
              {...register('url')}
            />
          </label>
          <label>
            {copy('wordpress_username')}
            <input required={!site} autoComplete="off" {...register('username')} />
          </label>
          <label>
            {copy('application_password')}
            <input
              required={!site}
              type="password"
              autoComplete="new-password"
              {...register('application_password')}
            />
          </label>
          <label>
            {copy('website_type')}
            <select {...register('website_type')}>
              {websiteTypes.map((type) => (
                <option key={type}>{type}</option>
              ))}
            </select>
          </label>
          <label>
            {copy('default_language')}
            <select {...register('language')}>
              <option value="en">{copy('english')}</option>
              <option value="fa">فارسی</option>
            </select>
          </label>
          <label>
            {copy('timezone')}
            <input required placeholder="Asia/Tehran" {...register('timezone')} />
          </label>
          <label>
            {copy('default_status')}
            <select {...register('default_status')}>
              <option value="draft">{copy('draft_option')}</option>
              <option value="pending">{copy('pending')}</option>
              <option value="private">{copy('private')}</option>
            </select>
          </label>
          <label>
            {copy('ai_provider')}
            <select {...register('provider_id')}>
              <option value="">{copy('server_default')}</option>
              {providers.data?.items
                .filter((row) => row.active)
                .map((provider) => (
                  <option key={provider.id} value={provider.id}>
                    {provider.name}
                  </option>
                ))}
            </select>
          </label>
          <label>
            {copy('blocked_tool_names')}
            <input placeholder={copy('comma_separated')} {...register('blocked_tools')} />
          </label>
        </div>
        <label className="check">
          <input type="checkbox" {...register('active')} />
          {copy('active_connection')}
        </label>
        <FormIssues control={control} />
        <Feedback action={action} />
        <div className="actions">
          <button className="primary" disabled={action.busy}>
            {copy('save_website')}
          </button>
          <Link className="secondary" href={site ? '/websites/' + site.id : '/websites'}>
            {copy('cancel')}
          </Link>
        </div>
      </form>
    </>
  )
}
