'use client'

import Link from 'next/link'
import { useParams, usePathname, useRouter } from 'next/navigation'
import { useTranslations } from 'next-intl'
import {
  Dropdown,
  DropdownItem,
  DropdownRadioGroup,
  DropdownRadioItem,
} from '@/components/ui/Dropdown'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { routes, websiteLink } from '@/constants/routes'
import { useWebsiteContext } from '@/hooks/useWebsiteContext'
import { useAppDispatch } from '@/redux/hooks'
import { websiteSelected } from '@/redux/slices/websiteSlice'

export function WebsiteSwitcher({ dir }) {
  const t = useTranslations('product')
  const dispatch = useAppDispatch()
  const router = useRouter()
  const pathname = usePathname()
  const { id: currentId } = useParams()
  const { activeSites, activeSite } = useWebsiteContext()
  const label = activeSite?.name || t('allWebsites')
  const onWebsiteDetails = typeof currentId === 'string' && pathname === websiteLink(currentId)

  function switchWebsite(id) {
    dispatch(websiteSelected(id))
    if (onWebsiteDetails && currentId !== id) router.replace(websiteLink(id))
  }

  return (
    <Dropdown
      dir={dir}
      className="website-switcher-menu"
      label={
        <button
          type="button"
          className="website-switcher"
          aria-label={t('siteContext')}
          title={label}
        >
          <MaterialSymbol name="language" size={18} />
          <bdi className="website-switcher-label">{label}</bdi>
          <MaterialSymbol name="chevron_right" size={16} className="website-switcher-chevron" />
        </button>
      }
    >
      <DropdownItem asChild>
        <Link className="dropdown-item website-switcher-all" href={routes.websites}>
          <MaterialSymbol name="language" size={17} />
          {t('allWebsites')}
        </Link>
      </DropdownItem>
      <DropdownRadioGroup value={activeSite?.id || ''} onValueChange={switchWebsite}>
        {activeSites.map((site) => (
          <DropdownRadioItem
            key={site.id}
            className="dropdown-item website-switcher-option"
            value={site.id}
          >
            <bdi>{site.name}</bdi>
            {site.id === activeSite?.id && <MaterialSymbol name="check" size={17} />}
          </DropdownRadioItem>
        ))}
      </DropdownRadioGroup>
    </Dropdown>
  )
}
