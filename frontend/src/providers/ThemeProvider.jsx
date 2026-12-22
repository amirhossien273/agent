'use client'

import { useEffect } from 'react'
import { NextIntlClientProvider } from 'next-intl'
import { useAppSelector } from '@/redux/hooks'
import { storageService } from '@/services/storageService'
import en from '@/messages/en.json'
import fa from '@/messages/fa.json'

export function ThemeProvider({ children }) {
  const { theme, locale } = useAppSelector((state) => state.settings)
  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
    document.documentElement.lang = locale
    document.documentElement.dir = locale === 'fa' ? 'rtl' : 'ltr'
    storageService.preferenceCookie('ui-locale', locale)
    storageService.preferenceCookie('ui-theme', theme)
  }, [theme, locale])
  return (
    <NextIntlClientProvider locale={locale} messages={locale === 'fa' ? fa : en} timeZone="UTC">
      {children}
    </NextIntlClientProvider>
  )
}
