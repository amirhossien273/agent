import { cookies } from 'next/headers'
import { getRequestConfig } from 'next-intl/server'
import { defaultLocale } from '@/config/appConfig'
import en from '@/messages/en.json'
import fa from '@/messages/fa.json'

export default getRequestConfig(async () => {
  const preferred = (await cookies()).get('ui-locale')?.value
  const locale = preferred === 'en' || preferred === 'fa' ? preferred : defaultLocale
  return { locale, messages: locale === 'fa' ? fa : en }
})
