import { getTranslations } from 'next-intl/server'
import { MaterialSymbol } from '@/components/ui/MaterialSymbol'
import { appName } from '@/config/appConfig'

export async function AuthLayout({ children }) {
  const t = await getTranslations('product')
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
            <span className="mark">
              <MaterialSymbol name="graphic_eq" />
            </span>
            <span>{appName}</span>
          </div>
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
