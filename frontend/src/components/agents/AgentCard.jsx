'use client'
import { useCopy } from '@/i18n/useCopy'

import Link from 'next/link'
import { useAppDispatch } from '@/redux/hooks'
import { agentSelected } from '@/redux/slices/agentSlice'
import { Badge } from '@/components/common'
import { routes } from '@/constants/routes'

export function AgentCard({ agent }) {
  const copy = useCopy()

  const dispatch = useAppDispatch()
  return (
    <article className="card stack">
      <div className="split">
        <h2>
          <Link className="text-link" href={routes.agents + '/' + agent.id}>
            {agent.name}
          </Link>
        </h2>
        <Badge>{agent.enabled ? 'enabled' : copy('inactive')}</Badge>
      </div>
      {agent.instructions && (
        <p dir="auto" className="preserve">
          {agent.instructions}
        </p>
      )}
      {agent.enabled && (
        <div>
          <Link
            className="secondary"
            href={
              agent.kind === 'seo'
                ? routes.seo
                : agent.kind === 'strategy'
                  ? routes.strategy
                  : agent.kind === 'workflow'
                    ? routes.workflows
                    : agent.kind === 'growth'
                      ? routes.growth
                      : routes.chat
            }
            onClick={() => agent.kind === 'content' && dispatch(agentSelected(agent.id))}
          >
            {copy(
              agent.kind === 'seo'
                ? 'seo_audit'
                : agent.kind === 'strategy'
                  ? 'strategy_agent'
                  : agent.kind === 'workflow'
                    ? 'workflow_agent'
                    : agent.kind === 'growth'
                      ? 'growth_agent'
                      : 'start_conversation',
            )}
          </Link>
        </div>
      )}
    </article>
  )
}
