'use client'

import Link from 'next/link'
import { useRef } from 'react'
import { useTranslations } from 'next-intl'
import { useWatch } from 'react-hook-form'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { Feedback, SitePicker } from '@/components/common'
import { FormIssues } from '@/components/forms/FormIssues'
import { Button } from '@/components/ui/Button'
import { routes } from '@/constants/routes'
import { useCopy } from '@/i18n/useCopy'

export function MessageInput({
  form,
  action,
  conversationId,
  sites,
  agents,
  templates,
  models,
  modelState,
  websiteName,
  defaultModelName,
  onSubmit,
  selectWebsite,
  selectAgent,
  selectModel,
  promptRef,
  mayConfigure,
  editable,
}) {
  const copy = useCopy()
  const t = useTranslations('product')
  const { handleSubmit, register, control, setValue } = form
  const websiteId = useWatch({ control, name: 'website_id' })
  const modelId = useWatch({ control, name: 'model_id' })
  const prompt = useWatch({ control, name: 'instruction' })
  const options = useRef(null)
  const activeSites = sites.filter((item) => item.active)
  const activeModels = models.filter((item) => item.active)
  const selectedWebsite = websiteName || activeSites.find((site) => site.id === websiteId)?.name
  const selectedModel = activeModels.find((model) => model.id === modelId)?.name || defaultModelName
  const disabled = action.busy || !prompt?.trim() || (!conversationId && !websiteId)
  const input = register('instruction')
  const sendLabel = action.busy ? t('working') : t('sendPrompt')

  return (
    <form
      className="chat-composer app-composer"
      onSubmit={(event) =>
        handleSubmit((values) => {
          if (options.current) options.current.open = false
          return onSubmit(values)
        })(event)
      }
      noValidate
    >
      <textarea
        required
        dir="auto"
        maxLength={8000}
        rows={1}
        enterKeyHint="send"
        aria-label={t('promptLabel')}
        placeholder={t('chatPlaceholder')}
        {...input}
        ref={(element) => {
          input.ref(element)
          promptRef.current = element
        }}
        onKeyDown={(event) => {
          if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault()
            if (!disabled) event.currentTarget.form?.requestSubmit()
          }
        }}
      />
      <div className="app-composer-bar">
        <details ref={options} className="composer-settings">
          <summary
            className="composer-settings-trigger"
            aria-label={t('conversationSettings')}
            title={t('conversationSettings')}
          >
            <MaterialSymbol name="tune" size={21} />
          </summary>
          <div className="composer-settings-panel">
            <h2>{t('conversationSettings')}</h2>
            {!conversationId && (
              <label>
                {copy('website')}
                <SitePicker
                  items={activeSites}
                  {...register('website_id', {
                    onChange: (event) => selectWebsite(event.target.value),
                  })}
                />
              </label>
            )}
            <label>
              {t('model')}
              <select
                {...register('model_id', { onChange: (event) => selectModel(event.target.value) })}
              >
                <option value="">{defaultModelName || copy('default_ai_model')}</option>
                {activeModels.map((model) => (
                  <option key={model.id} value={model.id}>
                    {model.name}
                  </option>
                ))}
              </select>
            </label>
            {templates.length > 0 && (
              <label>
                {copy('prompt_template')}
                <select
                  defaultValue=""
                  onChange={(event) => {
                    const template = templates.find((item) => item.id === event.target.value)
                    if (template) {
                      setValue('instruction', template.body)
                      options.current.open = false
                      promptRef.current?.focus()
                    }
                  }}
                >
                  <option value="">{copy('select_a_template')}</option>
                  {templates.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <details className="inline-advanced">
              <summary>{t('advanced')}</summary>
              {!conversationId && agents.some((item) => item.enabled) && (
                <label>
                  {copy('agent')}
                  <select
                    {...register('agent_id', {
                      onChange: (event) => selectAgent(event.target.value),
                    })}
                  >
                    <option value="">{copy('default_agent')}</option>
                    {agents
                      .filter((item) => item.enabled)
                      .map((item) => (
                        <option key={item.id} value={item.id}>
                          {item.name}
                        </option>
                      ))}
                  </select>
                </label>
              )}
              <label>
                {copy('json_parameters')}
                <textarea dir="ltr" {...register('parameters')} />
              </label>
            </details>
          </div>
        </details>
        <div className="app-composer-context">
          {selectedWebsite && (
            <span title={selectedWebsite}>
              <MaterialSymbol name="language" size={16} />
              <bdi>{selectedWebsite}</bdi>
            </span>
          )}
          {selectedModel && (
            <span title={selectedModel}>
              <MaterialSymbol name="memory" size={16} />
              <bdi>{selectedModel}</bdi>
            </span>
          )}
          {!selectedWebsite && !conversationId && !activeSites.length && editable && (
            <Link href={routes.createWebsite} className="text-link">
              {t('connectWebsite')}
            </Link>
          )}
          {!selectedModel && modelState && !activeModels.length && mayConfigure && (
            <Link href="/settings/models" className="text-link">
              {t('setupAI')}
            </Link>
          )}
        </div>
        <Button
          type="submit"
          className="app-send"
          disabled={disabled}
          aria-label={sendLabel}
          title={sendLabel}
        >
          <MaterialSymbol name="arrow_upward" size={22} />
          <span className="app-send-label">{sendLabel}</span>
        </Button>
      </div>
      <FormIssues control={control} />
      <Feedback action={action} />
    </form>
  )
}
