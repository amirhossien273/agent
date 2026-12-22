'use client'

import Link from 'next/link'
import { useState } from 'react'
import { useTranslations } from 'next-intl'
import { useForm, useWatch } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { CircleCheck, Cpu, Plus } from 'lucide-react'
import { aiModelApi, useGetAiModelsQuery } from '@/api/aiModelApi'
import { Badge, Feedback, Header, State } from '@/components/common'
import { FormIssues } from '@/components/forms/FormIssues'
import { Button } from '@/components/ui/Button'
import { Wizard, WizardReview } from '@/components/wizard/Wizard'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { useCopy } from '@/i18n/useCopy'
import { applyApiFieldErrors } from '@/utils/handleApiError'
import { routes } from '@/constants/routes'

const modelSchema = z.object({
  name: z.string().trim().min(1).max(120),
  model: z.string().trim().min(1).max(160),
  base_url: z.literal('').or(z.url({ protocol: /^https$/ }).max(500)),
  api_key: z.literal('').or(z.string().min(10).max(512)),
  max_tokens: z.number().int().min(256).max(32000),
  temperature: z.literal('').or(z.coerce.number().min(0).max(2)),
  active: z.boolean(),
  is_default: z.boolean(),
  supports_tool_calling: z.boolean(),
  supports_structured_output: z.boolean(),
})

function ModelWizard({ model, onClose }) {
  const copy = useCopy()
  const t = useTranslations('product')
  const [saved, setSaved] = useState(model)
  const [checked, setChecked] = useState(null)
  const action = useAction()
  const mutate = useMutationDispatcher()
  const form = useForm({
    resolver: zodResolver(modelSchema),
    defaultValues: {
      name: model?.name || '',
      model: model?.model || '',
      base_url: model?.base_url || '',
      api_key: '',
      max_tokens: model?.max_tokens || 6000,
      temperature: model?.temperature ?? '',
      active: model?.active ?? true,
      is_default: model?.is_default ?? false,
      supports_tool_calling: model?.supports_tool_calling ?? false,
      supports_structured_output: model?.supports_structured_output ?? false,
    },
  })
  const { control, register } = form
  const values = useWatch({ control })
  const connected =
    checked?.model === values.model && checked?.url === values.base_url && !values.api_key
  const fieldError = (error) => applyApiFieldErrors(error, form)
  const steps = [
    { title: t('modelInformation'), fields: ['name', 'model'] },
    {
      title: t('modelConnection'),
      fields: ['base_url', 'api_key'],
      description: t('modelConnectionDescription'),
    },
    { title: t('modelPreferences'), fields: ['max_tokens', 'temperature'] },
    { title: t('modelReview') },
  ]
  async function persist(values, testing = false) {
    const { api_key, ...fields } = values
    const active = testing ? true : fields.active
    const body = {
      ...fields,
      active,
      is_default: active && (testing ? Boolean(saved?.is_default) : fields.is_default),
      base_url: fields.base_url || null,
      temperature: fields.temperature === '' ? null : Number(fields.temperature),
      ...(api_key ? { api_key } : {}),
    }
    const result = saved
      ? await mutate(aiModelApi.endpoints.updateAiModel, { id: saved.id, body })
      : await mutate(aiModelApi.endpoints.createAiModel, body)
    setSaved(result)
    form.resetField('api_key', { defaultValue: '' })
    return result
  }

  async function test() {
    if (!(await form.trigger(['name', 'model', 'base_url', 'api_key'], { shouldFocus: true })))
      return
    setChecked(null)
    await action.run(
      async () => {
        const row = await persist(form.getValues(), true)
        form.setValue('active', true)
        await mutate(aiModelApi.endpoints.testAiModel, row.id)
        setChecked({ model: values.model, url: values.base_url })
      },
      null,
      fieldError,
    )
  }

  async function finish(values) {
    if (await action.run(() => persist(values), t('modelSaved'), fieldError)) onClose()
  }

  return (
    <Wizard
      form={form}
      steps={steps}
      onFinish={finish}
      busy={action.busy}
      finish={t('saveModel')}
      cancel={
        <Button type="button" variant="secondary" onClick={onClose}>
          {copy('cancel')}
        </Button>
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
              <span className="glyph">
                <Cpu size={18} aria-hidden />
              </span>
              <label>
                {copy('name')}
                <input maxLength={120} dir="auto" {...register('name')} />
              </label>
              <label>
                {copy('text_model')}
                <input dir="ltr" maxLength={160} {...register('model')} />
              </label>
              <p className="muted small">ArvanCloud AIaaS</p>
            </>
          )
        if (index === 1)
          return (
            <>
              <label>
                {copy('arvan_base_url')}
                <input dir="ltr" type="url" {...register('base_url')} />
              </label>
              <label>
                {copy('api_key_optional')}
                <input
                  type="password"
                  dir="ltr"
                  autoComplete="new-password"
                  {...register('api_key')}
                />
              </label>
              <div className="actions">
                <Button type="button" variant="secondary" onClick={test} disabled={action.busy}>
                  {t(saved && !saved.active ? 'enableAndTest' : 'saveAndTest')}
                </Button>
                {connected && (
                  <p className="notice-success" role="status">
                    <CircleCheck size={16} className="inline" /> {copy('arvan_model_connected')}
                  </p>
                )}
              </div>
            </>
          )
        if (index === 2)
          return (
            <details className="inline-advanced">
              <summary>{t('advanced')}</summary>
              <div className="form-grid">
                <label>
                  {copy('model_max_tokens')}
                  <input
                    type="number"
                    min={256}
                    max={32000}
                    {...register('max_tokens', { valueAsNumber: true })}
                  />
                </label>
                <label>
                  {copy('model_temperature')}
                  <input type="number" min={0} max={2} step="any" {...register('temperature')} />
                </label>
              </div>
              <label className="check">
                <input type="checkbox" {...register('supports_tool_calling')} />
                {copy('model_tool_calling')}
              </label>
              <label className="check">
                <input type="checkbox" {...register('supports_structured_output')} />
                {copy('model_json_mode')}
              </label>
              <p className="small muted">{t('verifiedCapabilities')}</p>
            </details>
          )
        return (
          <>
            <WizardReview
              entries={[
                [copy('name'), values.name],
                [
                  copy('text_model'),
                  <bdi key="model-id" dir="ltr">
                    {values.model}
                  </bdi>,
                ],
                [copy('connection'), connected ? copy('arvan_model_connected') : t('notTested')],
              ]}
            />
            <label className="check">
              <input type="checkbox" {...register('active')} />
              {copy('enabled')}
            </label>
            <label className="check">
              <input type="checkbox" disabled={!values.active} {...register('is_default')} />
              {copy('default_ai_model')}
            </label>
          </>
        )
      }}
    </Wizard>
  )
}

export default function AiModelSettings() {
  const t = useTranslations('product')
  const copy = useCopy()
  const query = useGetAiModelsQuery()
  const mutate = useMutationDispatcher()
  const action = useAction()
  const [selected, setSelected] = useState(null)
  if (selected)
    return (
      <>
        <Header title={selected === 'new' ? copy('add_ai_model') : t('editModel')}>
          <Button type="button" variant="secondary" onClick={() => setSelected(null)}>
            {t('models')}
          </Button>
        </Header>
        <ModelWizard
          model={selected === 'new' ? null : selected}
          onClose={() => setSelected(null)}
        />
      </>
    )
  return (
    <>
      <Header title={t('models')} description={t('modelsDescription')}>
        <Button type="button" onClick={() => setSelected('new')}>
          <Plus size={16} aria-hidden />
          {copy('add_ai_model')}
        </Button>
        <Link className="secondary" href={routes.settings}>
          {t('settings')}
        </Link>
      </Header>
      <Feedback action={action} />
      <State query={query} empty={false}>
        {({ items }) =>
          items.length ? (
            <section className="list-surface">
              {items.map((model) => (
                <div className="work-row model-row" key={model.id}>
                  <span className="glyph">
                    <Cpu size={18} aria-hidden />
                  </span>
                  <span className="row-core">
                    <strong className="row-title" dir="auto">
                      {model.name}
                    </strong>
                    <span className="row-secondary machine-text" dir="ltr">
                      {model.model}
                    </span>
                  </span>
                  {model.is_default && <Badge>{copy('default_ai_model')}</Badge>}
                  {!model.active && <Badge>{copy('model_disabled')}</Badge>}
                  <div className="actions">
                    <Button type="button" variant="secondary" onClick={() => setSelected(model)}>
                      {copy('edit')}
                    </Button>
                    <Button
                      type="button"
                      variant="secondary"
                      disabled={!model.active || action.busy}
                      onClick={() =>
                        action.run(
                          () => mutate(aiModelApi.endpoints.testAiModel, model.id),
                          copy('arvan_model_connected'),
                        )
                      }
                    >
                      {copy('test_connection')}
                    </Button>
                  </div>
                </div>
              ))}
            </section>
          ) : (
            <p className="card inline-empty">{t('emptyModels')}</p>
          )
        }
      </State>
    </>
  )
}
