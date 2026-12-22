'use client'

import Link from 'next/link'
import { useState } from 'react'
import { useLocale, useTranslations } from 'next-intl'
import { useForm, useWatch } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { CircleCheck, Globe2, Plug } from 'lucide-react'
import { useGetAiModelsQuery } from '@/api/aiModelApi'
import { brandProfileApi } from '@/api/brandProfileApi'
import { websiteApi } from '@/api/websiteApi'
import { PromptSuggestions } from '@/components/agents/PromptSuggestions'
import { Badge, Feedback, Header } from '@/components/common'
import { FormIssues } from '@/components/forms/FormIssues'
import { Button } from '@/components/ui/Button'
import { Wizard, WizardReview } from '@/components/wizard/Wizard'
import { routes } from '@/constants/routes'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { useCopy } from '@/i18n/useCopy'
import { useAppDispatch } from '@/redux/hooks'
import { draftPrepared } from '@/redux/slices/conversationSlice'
import { websiteSelected } from '@/redux/slices/websiteSlice'
import { createWebsiteSchema, websiteTypes } from '@/schemas/websiteSchema'
import { applyApiFieldErrors } from '@/utils/handleApiError'
import { useRouter } from 'next/navigation'

const onboarding = createWebsiteSchema.extend({
  username: z.string().max(160),
  application_password: z.string().max(160),
  brand_name: z.string().max(4000),
  industry: z.string().max(4000),
  services: z.string().max(4000),
  brand_tone: z.string().max(4000),
})

export default function WebsiteWizard() {
  const t = useTranslations('product')
  const copy = useCopy()
  const locale = useLocale()
  const router = useRouter()
  const dispatch = useAppDispatch()
  const models = useGetAiModelsQuery()
  const action = useAction()
  const mutate = useMutationDispatcher()
  const [site, setSite] = useState(null)
  const [finished, setFinished] = useState(false)
  const form = useForm({
    resolver: zodResolver(onboarding),
    defaultValues: {
      name: '',
      url: '',
      website_type: 'blog',
      username: '',
      application_password: '',
      brand_name: '',
      industry: '',
      services: '',
      brand_tone: '',
      language: locale === 'fa' ? 'fa' : 'en',
      timezone: 'UTC',
      default_status: 'draft',
      provider_id: '',
      active: true,
    },
  })
  const { register, control } = form
  const values = useWatch({ control })
  const activeModels = (models.data?.items || []).filter((model) => model.active)
  const credentialsTyped = Boolean(values.username || values.application_password)
  const confirmed = site?.connection_status === 'connected' && !credentialsTyped
  const failFields = (error) => applyApiFieldErrors(error, form)
  const fields = {
    name: values.name,
    url: values.url.trim(),
    website_type: values.website_type,
    language: values.language,
    timezone: values.timezone,
    default_status: values.default_status,
    provider_id: values.provider_id || null,
    active: true,
  }
  async function testConnection() {
    if (
      !(await form.trigger(['name', 'url', 'username', 'application_password'], {
        shouldFocus: true,
      }))
    )
      return
    if (
      (!site || credentialsTyped) &&
      (!values.username.trim() || !values.application_password.trim())
    ) {
      const field = values.username.trim() ? 'application_password' : 'username'
      form.setError(
        field,
        { type: 'required', message: t('connectionFieldsRequired') },
        { shouldFocus: true },
      )
      return
    }
    await action.run(
      async () => {
        let persisted = site
        if (!persisted || credentialsTyped) {
          const credentials = {
            username: values.username,
            application_password: values.application_password,
          }
          persisted = persisted
            ? await mutate(websiteApi.endpoints.updateWebsite, {
                id: persisted.id,
                body: credentials,
              })
            : await mutate(websiteApi.endpoints.createWebsite, { ...fields, ...credentials })
          setSite(persisted)
          form.resetField('username', { defaultValue: '' })
          form.resetField('application_password', { defaultValue: '' })
        }
        const verified = await mutate(websiteApi.endpoints.testConnection, persisted.id)
        setSite(verified)
      },
      null,
      failFields,
    )
  }

  async function finish(values) {
    const saved = await action.run(
      async () => {
        const settings = { ...fields }
        delete settings.url
        await mutate(websiteApi.endpoints.updateWebsite, { id: site.id, body: settings })
        const { brand_name, industry, services, brand_tone, language: primary_language } = values
        if (brand_name || industry || services || brand_tone) {
          await mutate(brandProfileApi.endpoints.saveBrandProfile, {
            id: site.id,
            body: { brand_name, industry, services, brand_tone, primary_language },
          })
        }
        return true
      },
      null,
      failFields,
    )
    if (saved) {
      dispatch(websiteSelected(site.id))
      setFinished(true)
    }
  }
  function start(prompt) {
    if (prompt) dispatch(draftPrepared({ text: prompt }))
    router.push(routes.chat)
  }

  if (finished)
    return (
      <section className="wizard stack">
        <Header title={t('websiteReady')} />
        <div className="card stack">
          <p className="notice-success" role="status">
            <CircleCheck size={18} className="inline" /> {site.name}
          </p>
          <div className="actions">
            <Button type="button" onClick={() => start()}>
              {t('startConversation')}
            </Button>
            <Link className="secondary" href={routes.websites + '/' + site.id}>
              {t('websiteOverview')}
            </Link>
          </div>
          <PromptSuggestions onSelect={start} />
        </div>
      </section>
    )

  const steps = [
    { title: t('websiteInfo'), fields: ['name', 'url', 'website_type'] },
    { title: t('connectWordPress'), description: t('wordpressCredentialsHelp') },
    {
      title: t('brandContext'),
      description: t('brandOptional'),
      fields: ['brand_name', 'industry', 'services', 'brand_tone', 'language'],
    },
    { title: t('aiConfiguration'), fields: ['provider_id', 'default_status', 'timezone'] },
    { title: t('reviewSetup') },
  ]
  return (
    <section className="wizard">
      <Header title={t('connectWebsite')} />
      <Wizard
        form={form}
        steps={steps}
        onFinish={finish}
        busy={action.busy}
        ready={(index) => index !== 1 || confirmed}
        finish={t('finishSetup')}
        cancel={
          <Link className="secondary" href={routes.websites}>
            {copy('cancel')}
          </Link>
        }
        footer={
          <>
            <FormIssues control={control} />
            <Feedback action={action} />
          </>
        }
      >
        {(index) => {
          if (index === 0)
            return (
              <div className="form-grid">
                <label>
                  {copy('website_name')}
                  <input dir="auto" maxLength={160} {...register('name')} />
                </label>
                <label>
                  {copy('canonical_https_url')}
                  <input
                    dir="ltr"
                    type="url"
                    readOnly={Boolean(site)}
                    placeholder="https://example.com"
                    {...register('url')}
                  />
                </label>
                <label>
                  {copy('website_type')}
                  <select {...register('website_type')}>
                    {websiteTypes.map((type) => (
                      <option value={type} key={type}>
                        {t('type_' + type)}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            )
          if (index === 1)
            return (
              <>
                <div className="form-grid">
                  <label>
                    {copy('wordpress_username')}
                    <input dir="ltr" autoComplete="off" {...register('username')} />
                  </label>
                  <label>
                    {copy('application_password')}
                    <input
                      dir="ltr"
                      type="password"
                      autoComplete="new-password"
                      {...register('application_password')}
                    />
                  </label>
                </div>
                <div className="actions">
                  <Button
                    type="button"
                    variant="secondary"
                    onClick={testConnection}
                    disabled={action.busy}
                  >
                    <Plug size={16} aria-hidden />
                    {t(site && !credentialsTyped ? 'testConnection' : 'saveAndTest')}
                  </Button>
                  {confirmed && <Badge>connected</Badge>}
                  {site && (
                    <Link className="text-link" href={routes.websites + '/' + site.id}>
                      {t('websiteOverview')}
                    </Link>
                  )}
                </div>
              </>
            )
          if (index === 2)
            return (
              <div className="form-grid">
                <label>
                  {t('brandName')}
                  <input dir="auto" {...register('brand_name')} />
                </label>
                <label>
                  {t('industry')}
                  <input dir="auto" {...register('industry')} />
                </label>
                <label>
                  {t('mainServices')}
                  <textarea dir="auto" {...register('services')} />
                </label>
                <div className="stack">
                  <label>
                    {copy('default_language')}
                    <select {...register('language')}>
                      <option value="fa">فارسی</option>
                      <option value="en">English</option>
                    </select>
                  </label>
                  <label>
                    {copy('tone')}
                    <input dir="auto" {...register('brand_tone')} />
                  </label>
                </div>
              </div>
            )
          if (index === 3)
            return (
              <>
                <label>
                  {t('model')}
                  <select {...register('provider_id')}>
                    <option value="">{copy('default_ai_model')}</option>
                    {activeModels.map((model) => (
                      <option key={model.id} value={model.id}>
                        {model.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  {copy('default_status')}
                  <select {...register('default_status')}>
                    <option value="draft">{copy('draft')}</option>
                    <option value="pending">{copy('pending')}</option>
                    <option value="private">{copy('private')}</option>
                  </select>
                </label>
                <details className="inline-advanced">
                  <summary>{t('advanced')}</summary>
                  <label>
                    {copy('timezone')}
                    <input dir="ltr" {...register('timezone')} />
                  </label>
                </details>
              </>
            )
          return (
            <>
              <span className="glyph">
                <Globe2 size={19} aria-hidden />
              </span>
              <WizardReview
                entries={[
                  [copy('website_name'), values.name],
                  [
                    copy('canonical_https_url'),
                    <bdi key="website-url" dir="ltr">
                      {values.url}
                    </bdi>,
                  ],
                  [
                    copy('connection'),
                    <Badge key="connection">{site?.connection_status || 'untested'}</Badge>,
                  ],
                  [
                    t('model'),
                    activeModels.find((model) => model.id === values.provider_id)?.name ||
                      copy('default_ai_model'),
                  ],
                ]}
              />
            </>
          )
        }}
      </Wizard>
    </section>
  )
}
