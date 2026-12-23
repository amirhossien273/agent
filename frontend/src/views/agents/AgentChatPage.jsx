'use client'

import Link from 'next/link'
import { useEffect, useRef, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { useLocale, useTranslations } from 'next-intl'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { useGetConversationQuery } from '@/api/conversationApi'
import { agentApi, useGetAgentsQuery } from '@/api/agentApi'
import { useGetAiModelsQuery } from '@/api/aiModelApi'
import { useGetWebsitesQuery } from '@/api/websiteApi'
import { useGetTemplatesQuery } from '@/api/workspaceApi'
import { State } from '@/components/common'
import { AgentAvatar } from '@/components/agents/AgentCharacter'
import { characterName } from '@/config/agentCharacters'
import { ChatWindow } from '@/components/agents/ChatWindow'
import { MessageInput } from '@/components/agents/MessageInput'
import { TaskPanel } from '@/components/tasks/TaskPanel'
import { PermissionGuard } from '@/guards/PermissionGuard'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { usePermissions } from '@/hooks/usePermissions'
import { useAppDispatch, useAppSelector } from '@/redux/hooks'
import { agentSelected } from '@/redux/slices/agentSlice'
import { websiteSelected } from '@/redux/slices/websiteSlice'
import { conversationOpened, draftConsumed, modelSelected } from '@/redux/slices/conversationSlice'
import { taskSelected } from '@/redux/slices/taskSlice'
import { selectWebsiteId } from '@/redux/selectors/websiteSelectors'
import { chatSchema } from '@/schemas/agentSchema'
import { applyApiFieldErrors } from '@/utils/handleApiError'
import { requestKey } from '@/utils/validators'
import { routes } from '@/constants/routes'
import { plainContent } from '@/utils/contentText'
import { terminalTaskStatuses } from '@/constants/statuses'

function Chat({ id, detail }) {
  const t = useTranslations('product')
  const locale = useLocale()
  const router = useRouter()
  const dispatch = useAppDispatch()
  const { can } = usePermissions()
  const websiteId = useAppSelector(selectWebsiteId)
  const agentId = useAppSelector((state) => state.agent.selectedId)
  const seed = useAppSelector((state) => state.conversation.draft)
  const modelId = useAppSelector((state) => state.conversation.modelId)
  const sites = useGetWebsitesQuery({ limit: 100 })
  const agents = useGetAgentsQuery(undefined, { skip: !!id })
  const templates = useGetTemplatesQuery()
  const models = useGetAiModelsQuery()
  const [current, setCurrent] = useState(null)
  const [tab, setTab] = useState('conversation')
  const [width, setWidth] = useState(43)
  const [target, setTarget] = useState(null)
  const [submitted, setSubmitted] = useState(null)
  const draft = useRef(null)
  const promptRef = useRef(null)
  const shell = useRef(null)
  const page = useRef(null)
  const action = useAction()
  const mutate = useMutationDispatcher()
  const form = useForm({
    resolver: zodResolver(chatSchema),
    defaultValues: {
      website_id: websiteId,
      agent_id: agentId,
      model_id: modelId,
      instruction: seed?.text || '',
      parameters: '',
    },
  })
  const { setValue, getValues } = form
  useEffect(() => {
    const viewport = window.visualViewport
    const workspace = page.current
    if (!viewport || !workspace) return
    const sync = () => {
      if (viewport.scale === 1)
        workspace.style.setProperty('--assistant-viewport', viewport.height + 'px')
    }
    sync()
    viewport.addEventListener('resize', sync)
    return () => viewport.removeEventListener('resize', sync)
  }, [])
  useEffect(() => {
    dispatch(conversationOpened(id || null))
    if (detail?.website_id) dispatch(websiteSelected(detail.website_id))
  }, [dispatch, id, detail?.website_id])
  useEffect(() => {
    if (seed && !id) {
      setValue('instruction', seed.text)
      dispatch(draftConsumed())
    }
  }, [dispatch, id, seed, setValue])
  useEffect(() => {
    if (!id) {
      const activeSites = sites.data?.items.filter((site) => site.active) || []
      const selected = activeSites.find((site) => site.id === websiteId) || activeSites[0]
      if (selected) {
        setValue('website_id', selected.id)
        if (selected.id !== websiteId) dispatch(websiteSelected(selected.id))
      } else if (!websiteId) setValue('website_id', '')
    }
  }, [dispatch, id, sites.data, websiteId, setValue])

  async function submit(values, overrideTarget) {
    await action.run(
      async () => {
        const selected = overrideTarget === undefined ? target : overrideTarget
        const parameters = values.parameters?.trim() ? JSON.parse(values.parameters) : {}
        const instruction = selected?.remoteId
          ? t('promptWithReference', {
              prompt: values.instruction,
              id: selected.remoteId,
              title: selected.title,
            })
          : values.instruction
        const body = {
          website_id: detail?.website_id || values.website_id,
          agent_id: (id ? detail.agent_id : values.agent_id) || null,
          model_id: values.model_id || null,
          conversation_id: id || null,
          execution_mode: 'review',
          prompt: instruction,
          parameters: {
            ...parameters,
            ...(selected?.id
              ? {
                  selected_content: {
                    id: selected.id,
                    title: selected.title,
                    excerpt: selected.excerpt,
                    collection: selected.collection,
                    body: selected.body,
                  },
                }
              : {}),
          },
        }
        const signature = JSON.stringify(body)
        if (draft.current?.signature !== signature) draft.current = { signature, key: requestKey() }
        const result = await mutate(agentApi.endpoints.executeAgent, {
          body,
          key: draft.current.key,
        })
        draft.current = null
        setCurrent(result.id)
        setSubmitted({ id: result.id, text: instruction })
        setTarget(null)
        dispatch(taskSelected(result.id))
        form.setValue('instruction', '')
        if (!id) router.push(routes.conversations + '/' + result.conversation_id)
      },
      null,
      (error) => applyApiFieldErrors(error, form, { prompt: 'instruction' }),
    )
  }

  function prefill(text) {
    setTab('conversation')
    form.setValue('instruction', text)
    requestAnimationFrame(() => promptRef.current?.focus())
  }
  function requestChanges(item) {
    const revision = item.document.wordpress_edit
    setTarget({
      id: item.id,
      title: item.title,
      excerpt: (item.document.excerpt || '').slice(0, 1000),
      remoteId: revision?.remote_id,
      collection: revision?.collection,
      body: revision ? undefined : plainContent(item.document.html).slice(0, 8000),
    })
    prefill('')
  }
  const taskId = current || detail?.tasks[0]?.id
  const latest = detail?.tasks.find((task) => task.id === taskId)
  const mayRegenerate = can('editContent') && !!latest && terminalTaskStatuses.has(latest.state)
  const storedMessages = detail?.messages || []
  const pendingMessage =
    submitted &&
    !storedMessages.some((message) => message.role === 'user' && message.body === submitted.text)
  const messages = pendingMessage
    ? [...storedMessages, { id: submitted.id, role: 'user', body: submitted.text }]
    : storedMessages
  const site = sites.data?.items.find((item) => item.id === (detail?.website_id || websiteId))
  const activeModels = models.data?.items.filter((model) => model.active) || []
  const defaultModelName = (
    activeModels.find((model) => model.id === site?.provider_id) ||
    activeModels.find((model) => model.is_default)
  )?.name

  return (
    <section className="assistant-page app-assistant" ref={page}>
      <div className="assistant-heading">
        <div className="assistant-heading-title">
          <AgentAvatar agent="assistant" size={64} />
          <div className="assistant-character-title">
            <h1 dir="auto">{detail?.title || characterName(t, 'assistant')}</h1>
            <p className="muted">
              {detail ? characterName(t, 'assistant') + ' · ' + t('assistant') : t('assistant')}
            </p>
          </div>
        </div>
        {id && (
          <Link
            className="secondary"
            href={routes.chat}
            aria-label={t('newConversation')}
            title={t('newConversation')}
          >
            <MaterialSymbol name="add" size={22} />
            <span className="assistant-new-label">{t('newConversation')}</span>
          </Link>
        )}
      </div>
      <div className="assistant-tabs tabs" role="group" aria-label={t('assistantWorkspace')}>
        <button
          type="button"
          aria-pressed={tab === 'conversation'}
          className={tab === 'conversation' ? 'selected' : ''}
          onClick={() => setTab('conversation')}
        >
          <MaterialSymbol name="chat_bubble" size={19} /> {t('conversation')}
        </button>
        <button
          type="button"
          aria-pressed={tab === 'preview'}
          className={tab === 'preview' ? 'selected' : ''}
          onClick={() => setTab('preview')}
        >
          <MaterialSymbol name="description" size={19} /> {t('preview')}
          {latest?.state === 'waiting_for_approval' && (
            <span className="preview-indicator" aria-hidden />
          )}
        </button>
      </div>
      <div
        ref={shell}
        className="assistant-shell"
        data-tab={tab}
        style={{ '--artifact-width': width + '%' }}
      >
        <div className="conversation-pane">
          <ChatWindow
            messages={messages}
            onSuggestion={prefill}
            onEdit={can('editContent') ? prefill : undefined}
            onRegenerate={
              mayRegenerate && !action.busy
                ? (text) => submit({ ...getValues(), instruction: text }, null)
                : undefined
            }
          />
          <PermissionGuard permission="editContent">
            {target && (
              <div className="actions small px-3">
                <strong dir="auto">{t('revising', { title: target.title })}</strong>
                <button type="button" className="text-link" onClick={() => setTarget(null)}>
                  {t('clearContext')}
                </button>
              </div>
            )}
            <MessageInput
              form={form}
              action={action}
              conversationId={id}
              sites={sites.data?.items || []}
              agents={(agents.data?.items || []).filter(
                (agent) => !agent.kind || agent.kind === 'content',
              )}
              templates={templates.data?.items || []}
              models={models.data?.items || []}
              modelState={models.isSuccess}
              onSubmit={(values) => submit(values)}
              selectWebsite={(value) => dispatch(websiteSelected(value))}
              selectAgent={(value) => dispatch(agentSelected(value))}
              selectModel={(value) => dispatch(modelSelected(value))}
              websiteName={site?.name}
              defaultModelName={defaultModelName}
              promptRef={promptRef}
              mayConfigure={can('manageWorkspace')}
              editable={can('manageSites')}
            />
          </PermissionGuard>
        </div>
        <div
          className="artifact-resize"
          role="separator"
          aria-orientation="vertical"
          aria-label={t('resizePreview')}
          aria-valuemin={30}
          aria-valuemax={65}
          aria-valuenow={width}
          tabIndex={0}
          onPointerDown={(event) => event.currentTarget.setPointerCapture(event.pointerId)}
          onPointerMove={(event) => {
            if (!event.currentTarget.hasPointerCapture(event.pointerId)) return
            const box = shell.current.getBoundingClientRect()
            const offset = locale === 'fa' ? event.clientX - box.left : box.right - event.clientX
            setWidth(Math.round(Math.min(65, Math.max(30, (offset / box.width) * 100))))
          }}
          onKeyDown={(event) => {
            if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return
            event.preventDefault()
            const expand = locale === 'fa' ? event.key === 'ArrowRight' : event.key === 'ArrowLeft'
            setWidth((current) => Math.min(65, Math.max(30, current + (expand ? 3 : -3))))
          }}
        />
        <section className="artifact-pane" aria-label={t('preview')}>
          {taskId ? (
            <TaskPanel key={taskId} id={taskId} compact onRequestChanges={requestChanges} />
          ) : (
            <div className="artifact-blank">
              <span className="glyph">
                <MaterialSymbol name="description" />
              </span>
              <h2>{t('preview')}</h2>
              <p className="muted">{t('emptyPreview')}</p>
            </div>
          )}
        </section>
      </div>
    </section>
  )
}

export default function AgentChatPage() {
  const { id } = useParams()
  const query = useGetConversationQuery(id, { skip: !id, pollingInterval: 5000 })
  return id ? (
    <State query={query}>{(detail) => <Chat key={id} id={id} detail={detail} />}</State>
  ) : (
    <Chat />
  )
}
