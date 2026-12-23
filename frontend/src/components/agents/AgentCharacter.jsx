import Image from 'next/image'
import { useTranslations } from 'next-intl'
import { agentCharacters, characterName } from '@/config/agentCharacters'

export function AgentAvatar({ agent, className = '', size = 72 }) {
  const character = agentCharacters[agent]
  return (
    <Image
      src={'/illustrations/team/' + character.id + '.svg'}
      alt=""
      width={size}
      height={size}
      unoptimized
      className={'agent-avatar ' + className}
      data-module={agent}
      data-character={character.id}
    />
  )
}

export function AgentHeading({ agent, title }) {
  const t = useTranslations('product')
  return (
    <div className="page-heading">
      <div className="agent-heading">
        <AgentAvatar agent={agent} size={84} />
        <div>
          <h1>{characterName(t, agent)}</h1>
          <p className="muted">{title || t(agent)}</p>
        </div>
      </div>
    </div>
  )
}
