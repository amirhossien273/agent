'use client'

import Link from 'next/link'
import { useTranslations } from 'next-intl'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { Dropdown, DropdownItem } from '@/components/ui/Dropdown'
import { Button } from '@/components/ui/Button'
import { routes } from '@/constants/routes'
import { appName } from '@/config/appConfig'
import { useAuth } from '@/hooks/useAuth'
import { useAction } from '@/hooks/useAction'
import { Feedback } from '@/components/common/Feedback'
import { useAppDispatch, useAppSelector } from '@/redux/hooks'
import { localeSet, themeSet } from '@/redux/slices/settingsSlice'
import { WebsiteSwitcher } from './WebsiteSwitcher'

export function Header() {
  const t = useTranslations('shell')
  const ui = useTranslations('product')
  const nav = useTranslations('nav')
  const dispatch = useAppDispatch()
  const { theme, locale } = useAppSelector((state) => state.settings)
  const { user, workspaceId, activateWorkspace, signOut } = useAuth()
  const action = useAction()
  const dark = theme === 'dark'
  return (
    <>
      <header className="topbar">
        <div className="topbar-leading">
          <Link className="home-brand" href={routes.dashboard} aria-label={ui('home')}>
            <span className="mark">
              <MaterialSymbol name="graphic_eq" size={21} />
            </span>
            <span className="home-brand-label">{appName}</span>
          </Link>
        </div>
        <div className="topbar-context">
          <WebsiteSwitcher dir={locale === 'fa' ? 'rtl' : 'ltr'} />
          <div className="header-actions">
            {user.workspaces.length > 1 && (
              <select
                className="workspace-picker"
                aria-label={t('workspace')}
                value={workspaceId || ''}
                onChange={(event) => activateWorkspace(event.target.value)}
              >
                {user.workspaces.map((item) => (
                  <option value={item.id} key={item.id}>
                    {item.name}
                  </option>
                ))}
              </select>
            )}
            <Button
              type="button"
              variant="icon"
              className="wide-only"
              aria-label={t('language')}
              onClick={() => dispatch(localeSet(locale === 'fa' ? 'en' : 'fa'))}
            >
              {locale === 'fa' ? 'EN' : 'فا'}
            </Button>
            <Button
              type="button"
              variant="icon"
              className="wide-only"
              aria-label={t('theme')}
              aria-pressed={dark}
              onClick={() => dispatch(themeSet(dark ? 'light' : 'dark'))}
            >
              <MaterialSymbol name={dark ? 'light_mode' : 'dark_mode'} size={20} />
            </Button>
            <Link
              className="icon"
              href={routes.settings}
              aria-label={ui('settings')}
              title={ui('settings')}
            >
              <MaterialSymbol name="settings" size={21} />
            </Link>
            <Dropdown
              label={
                <button type="button" className="avatar" aria-label={t('account')}>
                  {user.name.slice(0, 1).toUpperCase()}
                </button>
              }
            >
              <DropdownItem asChild>
                <Link className="dropdown-item" href={routes.profile}>
                  {nav('profile')}
                </Link>
              </DropdownItem>
              <DropdownItem
                className="dropdown-item mobile-preference"
                onSelect={() => dispatch(localeSet(locale === 'fa' ? 'en' : 'fa'))}
              >
                {ui(locale === 'fa' ? 'switchEnglish' : 'switchPersian')}
              </DropdownItem>
              <DropdownItem
                className="dropdown-item mobile-preference"
                onSelect={() => dispatch(themeSet(dark ? 'light' : 'dark'))}
              >
                {ui(dark ? 'lightTheme' : 'darkTheme')}
              </DropdownItem>
              <DropdownItem className="dropdown-item" onSelect={() => action.run(signOut)}>
                {t('signOut')}
              </DropdownItem>
            </Dropdown>
          </div>
        </div>
      </header>
      <Feedback action={action} />
    </>
  )
}
