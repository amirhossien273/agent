'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useTranslations } from 'next-intl'
import { useForm, useWatch } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import {
  Building2,
  FileText,
  Globe2,
  LayoutTemplate,
  Package,
  CircleHelp,
  ScrollText,
  Tag,
  UserRound,
} from 'lucide-react'
import { Feedback, SitePicker } from '@/components/common'
import { FormIssues } from '@/components/forms/FormIssues'
import { Wizard, WizardReview } from '@/components/wizard/Wizard'
import { routes, tasksLink } from '@/constants/routes'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { useUnsavedChanges } from '@/hooks/useUnsavedChanges'
import { useAppSelector } from '@/redux/hooks'
import { selectWebsiteId } from '@/redux/selectors/websiteSelectors'
import { commaList, requestKey } from '@/utils/validators'
import { applyApiFieldErrors } from '@/utils/handleApiError'
import { contentApi } from '@/api/contentApi'
import { contentSchema } from '@/schemas/contentSchema'
import { useCopy } from '@/i18n/useCopy'

const types = [
  ['article', FileText],
  ['custom', Globe2],
  ['landing', LayoutTemplate],
  ['service', Building2],
  ['about', UserRound],
  ['faq', CircleHelp],
  ['contact', ScrollText],
  ['product', Package],
  ['category', Tag],
]

export default function ContentForm({ sites }) {
  const copy = useCopy()
  const t = useTranslations('product')
  const action = useAction()
  const mutate = useMutationDispatcher()
  const router = useRouter()
  const websiteId = useAppSelector(selectWebsiteId)
  const available = sites.filter((site) => site.active)
  const form = useForm({
    resolver: zodResolver(contentSchema),
    defaultValues: {
      website_id: available.some((site) => site.id === websiteId)
        ? websiteId
        : available[0]?.id || '',
      content_type: 'article',
      topic: '',
      title: '',
      primary_keyword: '',
      secondary_keywords: '',
      audience: '',
      language: '',
      headings: '',
      instructions: '',
      word_count: 1000,
      tone: '',
      faq: false,
      generate_image: false,
      internal_links: true,
      seo: true,
      destination: 'local',
      status: '',
      mode: 'review',
    },
  })
  const {
    register,
    control,
    reset,
    formState: { isDirty },
  } = form
  const values = useWatch({ control })
  useUnsavedChanges(isDirty)
  const steps = [
    { title: t('contentType'), fields: ['website_id', 'content_type'] },
    { title: t('contentObjective'), fields: ['topic', 'title', 'audience'] },
    {
      title: t('writingPreferences'),
      fields: ['language', 'tone', 'word_count', 'primary_keyword'],
    },
    {
      title: t('optionalFeatures'),
      fields: ['secondary_keywords', 'instructions', 'headings', 'destination', 'status', 'mode'],
    },
    { title: t('reviewPrompt') },
  ]
  async function submit(values) {
    const task = await action.run(
      () =>
        mutate(contentApi.endpoints.generateContent, {
          body: {
            ...values,
            status: values.status || undefined,
            language: values.language || null,
            tone: values.tone || 'professional',
            secondary_keywords: commaList(values.secondary_keywords),
            headings: commaList(values.headings),
          },
          key: requestKey(),
        }),
      null,
      (error) => applyApiFieldErrors(error, form),
    )
    if (task) {
      reset(values)
      router.push(tasksLink(task.id))
    }
  }
  function options(items) {
    return items.map(([key, Icon]) => (
      <label className="option-tile" key={key}>
        <input type="radio" value={key} {...register('content_type')} />
        <Icon size={18} aria-hidden />
        <span>{t('kind_' + key)}</span>
      </label>
    ))
  }
  if (!available.length)
    return (
      <div className="card stack">
        <p>{t('emptySites')}</p>
        <Link className="primary justify-self-start" href={routes.websites}>
          {t('websites')}
        </Link>
      </div>
    )
  return (
    <Wizard
      form={form}
      steps={steps}
      onFinish={submit}
      busy={action.busy}
      finish={copy('generate_content')}
      cancel={
        <Link className="secondary" href={routes.contents}>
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
            <>
              <label>
                {copy('website')}
                <SitePicker items={available} {...register('website_id')} />
              </label>
              <div className="option-grid">{options(types.slice(0, 6))}</div>
              <details className="inline-advanced">
                <summary>{t('moreContentTypes')}</summary>
                <div className="option-grid">{options(types.slice(6))}</div>
              </details>
            </>
          )
        if (index === 1)
          return (
            <>
              <label>
                {copy('topic')}
                <input dir="auto" maxLength={500} {...register('topic')} />
              </label>
              <label>
                {copy('title_input')}
                <input dir="auto" maxLength={250} {...register('title')} />
              </label>
              <label>
                {copy('target_audience')}
                <input dir="auto" maxLength={1000} {...register('audience')} />
              </label>
              <label>
                {t('mainInstruction')}
                <textarea dir="auto" maxLength={4000} {...register('instructions')} />
              </label>
            </>
          )
        if (index === 2)
          return (
            <div className="form-grid">
              <label>
                {copy('language')}
                <select {...register('language')}>
                  <option value="">{copy('website_language')}</option>
                  <option value="fa">فارسی</option>
                  <option value="en">English</option>
                </select>
              </label>
              <label>
                {copy('tone')}
                <input dir="auto" placeholder={t('exampleTone')} {...register('tone')} />
              </label>
              <label>
                {copy('word_count')}
                <input
                  type="number"
                  min={100}
                  max={3500}
                  {...register('word_count', { valueAsNumber: true })}
                />
              </label>
              <label>
                {copy('primary_keyword')}
                <input dir="auto" maxLength={120} {...register('primary_keyword')} />
              </label>
            </div>
          )
        if (index === 3)
          return (
            <>
              {['seo', 'internal_links', 'faq'].map((key) => (
                <label className="check" key={key}>
                  <input type="checkbox" {...register(key)} />
                  {t('option_' + key)}
                </label>
              ))}
              <details className="inline-advanced">
                <summary>{t('advanced')}</summary>
                <div className="form-grid">
                  <label>
                    {copy('secondary_keywords')}
                    <input dir="auto" {...register('secondary_keywords')} />
                  </label>
                  <label>
                    {copy('heading_structure')}
                    <input dir="auto" {...register('headings')} />
                  </label>
                  <label>
                    {copy('save_to')}
                    <select {...register('destination')}>
                      <option value="local">{copy('content_studio')}</option>
                      <option value="posts">{copy('wordpress_post')}</option>
                      <option value="pages">{copy('wordpress_page')}</option>
                    </select>
                  </label>
                  {values.destination !== 'local' && (
                    <>
                      <label>
                        {copy('publishing_status')}
                        <select {...register('status')}>
                          <option value="">{copy('website_default')}</option>
                          <option value="draft">{copy('draft')}</option>
                          <option value="pending">{copy('request_wordpress_review')}</option>
                          <option value="private">{copy('request_private_publication')}</option>
                          <option value="publish">{copy('request_publication')}</option>
                        </select>
                      </label>
                      <label>
                        {copy('execution_mode')}
                        <select {...register('mode')}>
                          <option value="review">{copy('review')}</option>
                          <option value="automatic">{copy('automatic')}</option>
                        </select>
                      </label>
                    </>
                  )}
                </div>
              </details>
            </>
          )
        return (
          <>
            <WizardReview
              entries={[
                [copy('website'), available.find((site) => site.id === values.website_id)?.name],
                [copy('content_type'), t('kind_' + values.content_type)],
                [copy('topic'), values.topic],
                [copy('target_audience'), values.audience],
                [copy('word_count'), values.word_count],
                [
                  copy('save_to'),
                  copy(
                    values.destination === 'local'
                      ? 'content_studio'
                      : values.destination === 'pages'
                        ? 'wordpress_page'
                        : 'wordpress_post',
                  ),
                ],
              ]}
            />
            <p className="preserve" dir="auto">
              {t('contentPromptPreview', {
                kind: t('kind_' + values.content_type),
                topic: values.topic,
                words: values.word_count,
              })}
            </p>
            {values.instructions && (
              <p className="preserve" dir="auto">
                {values.instructions}
              </p>
            )}
          </>
        )
      }}
    </Wizard>
  )
}
