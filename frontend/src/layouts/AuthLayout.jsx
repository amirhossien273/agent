import { getLocale, getTranslations } from 'next-intl/server'
import Image from 'next/image'
import { BrandMark } from '@/components/ui/BrandMark'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { getAppName } from '@/config/appConfig'

export async function AuthLayout({ children }) {
  const [t, locale] = await Promise.all([getTranslations('product'), getLocale()])
  const steps = [
    { key: 'connectWebsite', icon: 'language' },
    { key: 'assistant', icon: 'auto_awesome' },
    { key: 'reviewTask', icon: 'check' },
  ]
  return (
    <main className="auth-workspace">
      <div className="auth-frame">
        <aside className="auth-feature">
          <div className="auth-brand">
            <BrandMark size={46} />
            <span>{getAppName(locale)}</span>
          </div>
          <Image
            className="webo-auth-character"
            src="/illustrations/webo-character.svg"
            alt=""
            width={240}
            height={240}
            unoptimized
            priority
          />
          <div className="auth-feature-content">
            <h2>{t('authHeadline')}</h2>
            <p>{t('authDescription')}</p>
            <ul>
              {steps.map(({ key, icon }) => (
                <li key={key}>
                  <MaterialSymbol name={icon} size={20} />
                  {t(key)}
                </li>
              ))}
            </ul>
          </div>
        </aside>
        <div className="auth-workform">{children}</div>
      </div>
    </main>
  )
}
