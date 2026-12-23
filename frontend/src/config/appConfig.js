const configuredName = process.env.NEXT_PUBLIC_APP_NAME?.trim()
const customName =
  configuredName && !['WordPress AI Agent', 'WEBO', 'Webo', 'وِبو'].includes(configuredName)
    ? configuredName
    : null

export const appName = customName || 'WEBO'
export const getAppName = (locale) => customName || (locale === 'fa' ? 'وِبو' : 'WEBO')
export const defaultLocale = process.env.NEXT_PUBLIC_DEFAULT_LOCALE === 'en' ? 'en' : 'fa'
