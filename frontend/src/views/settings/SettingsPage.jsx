'use client'
import { useCopy } from '@/i18n/useCopy'

import Link from 'next/link'
import { useTranslations } from 'next-intl'
import {
  BookOpen,
  Bot,
  ChartNoAxesCombined,
  ChevronRight,
  Cpu,
  Images,
  ScanSearch,
  SwatchBook,
} from 'lucide-react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useGetToolsQuery } from '@/api/agentApi'
import { workspaceApi, useGetMembersQuery, useGetPolicyQuery } from '@/api/workspaceApi'
import { Badge, Feedback, Header, State } from '@/components/common'
import { FormIssues } from '@/components/forms/FormIssues'
import { Button } from '@/components/ui/Button'
import { routes } from '@/constants/routes'
import { roles } from '@/constants/roles'
import { useAction } from '@/hooks/useAction'
import { useAuth } from '@/hooks/useAuth'
import { useMutationDispatcher } from '@/hooks/useMutationDispatcher'
import { usePermissions } from '@/hooks/usePermissions'
import { memberSchema, policySchema, workspaceSchema } from '@/schemas/settingsSchema'
import { applyApiFieldErrors } from '@/utils/handleApiError'
import { commaList } from '@/utils/validators'

function SettingsForm({
  title,
  schema,
  defaults,
  onSave,
  success,
  label,
  children,
  resetAfterSave = true,
}) {
  const form = useForm({ resolver: zodResolver(schema), defaultValues: defaults })
  const action = useAction()
  return (
    <form
      className="card"
      onSubmit={form.handleSubmit(async (values) => {
        const saved = await action.run(
          () => onSave(values),
          success,
          (error) => applyApiFieldErrors(error, form),
        )
        if (saved && resetAfterSave) form.reset()
      })}
    >
      <h2>{title}</h2>
      {children(form.register)}
      <FormIssues control={form.control} />
      <Feedback action={action} />
      <div>
        <Button disabled={action.busy}>{label}</Button>
      </div>
    </form>
  )
}

function Policy({ data, tools }) {
  const copy = useCopy()

  const mutate = useMutationDispatcher()
  return (
    <SettingsForm
      title={copy('execution_policy')}
      schema={policySchema}
      defaults={{
        ...data,
        blocked_tools: data.blocked_tools.join(', '),
        daily_ai_budget_usd: data.daily_ai_budget_usd?.toString() || '',
      }}
      onSave={(values) =>
        mutate(workspaceApi.endpoints.setPolicy, {
          automatic_tools: values.automatic_tools,
          blocked_tools: commaList(values.blocked_tools),
          daily_ai_budget_usd:
            values.daily_ai_budget_usd === '' ? null : Number(values.daily_ai_budget_usd),
        })
      }
      success={copy('workspace_policy_saved')}
      label={copy('save_policy')}
      resetAfterSave={false}
    >
      {(register) => (
        <>
          <label>
            {copy('daily_ai_budget_usd')}
            <input type="number" min={0} step="0.01" {...register('daily_ai_budget_usd')} />
          </label>
          <label>
            {copy('blocked_tool_names')}
            <input placeholder={copy('comma_separated')} {...register('blocked_tools')} />
          </label>
          <fieldset>
            <legend>{copy('allow_automatic_wordpress_operations')}</legend>
            <div className="stack">
              {tools
                .filter((tool) => tool.policy === 'remote')
                .map((tool) => (
                  <label key={tool.name} className="check">
                    <input type="checkbox" value={tool.name} {...register('automatic_tools')} />
                    {tool.name.replaceAll('_', ' ')}
                  </label>
                ))}
            </div>
          </fieldset>
        </>
      )}
    </SettingsForm>
  )
}

export default function SettingsPage() {
  const copy = useCopy()
  const t = useTranslations('product')

  const { activateWorkspace, refreshUser } = useAuth()
  const { can } = usePermissions()
  const admin = can('manageWorkspace')
  const tools = useGetToolsQuery(undefined, { skip: !admin })
  const policy = useGetPolicyQuery(undefined, { skip: !admin })
  const members = useGetMembersQuery(undefined, { skip: !admin })
  const mutate = useMutationDispatcher()

  async function createWorkspace(body) {
    const result = await mutate(workspaceApi.endpoints.createWorkspace, body)
    await refreshUser()
    activateWorkspace(result.id)
    return result
  }

  return (
    <>
      <Header
        title={copy('settings')}
        description={copy('manage_workspace_access_agent_configurations_and_ai_providers')}
      />
      <div className="stack">
        <section className="settings-shortcuts" aria-label={t('settings')}>
          {[
            ['models', '/settings/models', admin, Cpu],
            ['templates', routes.templates, true, BookOpen],
            ['agents', routes.agents, can('manageAgents'), Bot],
            ['brands', routes.brands, can('manageSites'), SwatchBook],
            ['media', routes.media, true, Images],
            ['seo', routes.seo, true, ScanSearch],
            ['reports', routes.reports, can('viewReports'), ChartNoAxesCombined],
          ]
            .filter(([, , visible]) => visible)
            .map(([key, href, , Icon]) => (
              <Link key={key} className="settings-shortcut" href={href}>
                <span className="workspace-icon">
                  <Icon size={17} aria-hidden />
                </span>
                <span className="row-title">{t(key)}</span>
                <ChevronRight className="directional settings-chevron" size={16} aria-hidden />
              </Link>
            ))}
        </section>
        <div className="settings-grid">
          <SettingsForm
            title={copy('create_workspace')}
            schema={workspaceSchema}
            onSave={createWorkspace}
            label={copy('create_workspace')}
          >
            {(register) => (
              <label>
                {copy('name')}
                <input required maxLength={120} {...register('name')} />
              </label>
            )}
          </SettingsForm>
          {admin && (
            <>
              <SettingsForm
                title={copy('workspace_members')}
                schema={memberSchema}
                defaults={{ role: 'viewer' }}
                label={copy('save_member')}
                success={copy('workspace_role_saved')}
                onSave={(body) => mutate(workspaceApi.endpoints.setMember, body)}
              >
                {(register) => (
                  <>
                    <label>
                      {copy('registered_email')}
                      <input type="email" required {...register('email')} />
                    </label>
                    <label>
                      {copy('role')}
                      <select {...register('role')}>
                        {roles
                          .filter((role) => role !== 'admin')
                          .map((role) => (
                            <option key={role}>{role}</option>
                          ))}
                      </select>
                    </label>
                    {members.data?.map((row) => (
                      <div className="split settings-member" key={row.id}>
                        <bdi dir="ltr">{row.email}</bdi>
                        <Badge>{row.role}</Badge>
                      </div>
                    ))}
                  </>
                )}
              </SettingsForm>
              <details className="inline-advanced">
                <summary>{t('advancedWorkspace')}</summary>
                <State query={policy}>
                  {(data) => <Policy data={data} tools={tools.data || []} />}
                </State>
              </details>
            </>
          )}
        </div>
      </div>
    </>
  )
}
