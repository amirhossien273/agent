import Link from 'next/link'
import Image from 'next/image'
import { useTranslations } from 'next-intl'
import { AgentAvatar } from '@/components/agents/AgentCharacter'
import { agentCharacters, characterName } from '@/config/agentCharacters'
import { LayeredIcon } from '@/components/ui/LayeredIcon'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { primaryNavigation, secondaryNavigation } from '@/config/navigationConfig'
import { websiteLink } from '@/constants/routes'
import { useWebsiteContext } from '@/hooks/useWebsiteContext'

export function WorkspaceCards() {
  const t = useTranslations('product')
  const { activeSite } = useWebsiteContext()

  return (
    <div className="workspace-modules">
      {primaryNavigation.map(({ key, href, tone }) => {
        const site = key === 'websites' ? activeSite : undefined
        const destination = site ? websiteLink(site.id) : href
        const character = agentCharacters[key]
        return (
          <Link
            key={key}
            href={destination}
            className="workspace-module"
            data-tone={character?.tone || tone}
          >
            {character ? (
              <AgentAvatar agent={key} className="module-art" size={176} />
            ) : key === 'tasks' ? (
              <Image
                src="/illustrations/team/tasks.svg"
                alt=""
                width={176}
                height={176}
                unoptimized
                className="module-art agent-avatar"
                data-module="tasks"
              />
            ) : (
              <span className="module-art" data-module={key} aria-hidden="true" />
            )}
            <bdi className="module-name" title={site?.name}>
              {character ? characterName(t, key) : site?.name || t(key)}
            </bdi>
            {character && <span className="module-role">{t(key)}</span>}
            <span className="module-description">
              {t(site ? 'websiteOverview' : `moduleDescriptions.${key}`)}
            </span>
            <span className="module-arrow">
              <MaterialSymbol name="arrow_forward" size={19} className="directional" />
            </span>
          </Link>
        )
      })}
    </div>
  )
}

export function WorkspaceTools({ can }) {
  const t = useTranslations('product')
  const available = secondaryNavigation.filter((item) => !item.permission || can(item.permission))

  return (
    <div className="workspace-tools">
      {available.map(({ key, href, icon, tone }) => (
        <Link className="workspace-tool" key={key} href={href} data-tone={tone}>
          <LayeredIcon name={icon} />
          <span>{t(key)}</span>
          <MaterialSymbol name="chevron_right" size={19} className="directional tool-arrow" />
        </Link>
      ))}
    </div>
  )
}
