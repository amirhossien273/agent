'use client'
import { useCopy } from '@/i18n/useCopy'

import { useState } from 'react'
import Link from 'next/link'
import { useGetAgentsQuery } from '@/api/agentApi'
import { Header, State } from '@/components/common'
import { Button } from '@/components/ui/Button'
import { AgentCard } from '@/components/agents/AgentCard'
import { AgentForm } from '@/components/forms/AgentForm'
import { PermissionGuard } from '@/guards/PermissionGuard'
import { routes } from '@/constants/routes'

export default function AgentsPage() {
  const copy = useCopy()

  const query = useGetAgentsQuery()
  const [creating, setCreating] = useState(false)
  return (
    <>
      <Header title={copy('ai_agents')}>
        <Link className="primary" href={routes.chat}>
          {copy('start_chat')}
        </Link>
        <PermissionGuard permission="manageAgents" hide>
          <Button variant="secondary" onClick={() => setCreating(!creating)}>
            {creating ? copy('close_form') : copy('add_agent')}
          </Button>
        </PermissionGuard>
      </Header>
      <div className="stack">
        {creating && (
          <PermissionGuard permission="manageAgents">
            <AgentForm onSaved={() => setCreating(false)} />
          </PermissionGuard>
        )}
        <State query={query}>
          {(data) => (
            <div className="settings-grid">
              {data.items.map((agent) => (
                <AgentCard key={agent.id} agent={agent} />
              ))}
            </div>
          )}
        </State>
      </div>
    </>
  )
}
