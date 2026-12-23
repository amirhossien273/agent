import { cookies } from 'next/headers'
import { getLocale } from 'next-intl/server'
import { appName } from '@/config/appConfig'
import { AppProviders } from '@/providers/AppProviders'
import './globals.css'

export const viewport = { viewportFit: 'cover', interactiveWidget: 'resizes-content' }

export const metadata = {
  title: appName,
  description: 'Intelligent website growth, SEO, content and automated workflows.',
  icons: { icon: '/icons/webo-character-mark.svg' },
}

export default async function RootLayout({ children }) {
  const [locale, jar] = await Promise.all([getLocale(), cookies()])
  const theme = jar.get('ui-theme')?.value === 'dark' ? 'dark' : 'light'
  return (
    <html
      lang={locale}
      dir={locale === 'fa' ? 'rtl' : 'ltr'}
      className={theme === 'dark' ? 'dark' : undefined}
      suppressHydrationWarning
    >
      <body>
        <AppProviders preferences={{ locale, theme }}>{children}</AppProviders>
      </body>
    </html>
  )
}
