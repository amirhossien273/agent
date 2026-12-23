'use client'
import { useCopy } from '@/i18n/useCopy'

import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { agentApi } from '@/api/agentApi'
import { agentSchema } from '@/schemas/agentSchema'
import { Feedback } from '@/components/common'
import { Button } from '@/components/ui/Button'
import { useAction } from '@/hooks/useAction'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { useUnsavedChanges } from '@/hooks/useUnsavedChanges'
import { applyApiFieldErrors } from '@/utils/handleApiError'
import { commaList } from '@/utils/validators'
import { FormIssues } from './FormIssues'

export function AgentForm({ agent, onSaved }) {
  const copy = useCopy()

  const form = useForm({
    resolver: zodResolver(agentSchema),
    defaultValues: {
      kind: agent?.kind || 'content',
      name: agent?.name || '',
      instructions: agent?.instructions || '',
      allowed_tools: agent?.allowed_tools?.join(', ') || '',
      enabled: agent?.enabled ?? true,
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
  const action = useAction()
  const mutate = useMutationDispatcher()
  return (
    <form
      className="card"
      onSubmit={handleSubmit(async (values) => {
        const { kind, ...rest } = values
        const body = {
          ...rest,
          ...(!agent ? { kind } : {}),
          allowed_tools: commaList(values.allowed_tools),
        }
        const result = await action.run(
          () =>
            agent
              ? mutate(agentApi.endpoints.updateAgent, { id: agent.id, body })
              : mutate(agentApi.endpoints.createAgent, body),
          copy('agent_saved'),
          (error) => applyApiFieldErrors(error, form),
        )
        if (result) {
          reset(values)
          onSaved?.(result)
        }
      })}
    >
      <h2>{agent ? copy('edit_agent') : copy('new_agent')}</h2>
      <label>
        {copy('name')}
        <input required {...register('name')} />
      </label>
      {!agent && (
        <label>
          {copy('agent_kind')}
          <select {...register('kind')}>
            <option value="content">{copy('content_agent')}</option>
            <option value="seo">{copy('seo_agent')}</option>
            <option value="strategy">{copy('strategy_agent')}</option>
            <option value="workflow">{copy('workflow_agent')}</option>
            <option value="growth">{copy('growth_agent')}</option>
          </select>
        </label>
      )}
      <label>
        {copy('instructions')}
        <textarea dir="auto" {...register('instructions')} />
      </label>
      <label>
        {copy('allowed_tool_names')}
        <input placeholder={copy('comma_separated')} {...register('allowed_tools')} />
      </label>
      <label className="check">
        <input type="checkbox" {...register('enabled')} />
        {copy('enabled')}
      </label>
      <FormIssues control={control} />
      <Feedback action={action} />
      <div>
        <Button disabled={action.busy}>{copy('save_agent')}</Button>
      </div>
    </form>
  )
}
