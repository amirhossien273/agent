'use client'
import { useCopy } from '@/i18n/useCopy'

import Link from 'next/link'
import { useParams } from 'next/navigation'
import { useGetAgentQuery } from '@/api/agentApi'
import { Header, State } from '@/components/common'
import { AgentCard } from '@/components/agents/AgentCard'
import { AgentForm } from '@/components/forms/AgentForm'
import { PermissionGuard } from '@/guards/PermissionGuard'
import { routes } from '@/constants/routes'

export default function AgentDetailsPage() {
  const copy = useCopy()

  const { id } = useParams()
  const query = useGetAgentQuery(id)
  return (
    <State query={query}>
      {(agent) => (
        <>
          <Header title={agent.name}>
            <Link className="secondary" href={routes.agents}>
              {copy('all_agents')}
            </Link>
          </Header>
          <div className="stack">
            <AgentCard agent={agent} />
            <PermissionGuard permission="manageAgents" hide>
              <AgentForm key={agent.id} agent={agent} />
            </PermissionGuard>
          </div>
        </>
      )}
    </State>
  )
}
