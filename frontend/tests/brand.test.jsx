import { render, screen } from '@testing-library/react'
import { AuthLayout } from '@/layouts/AuthLayout'
import { getAppName } from '@/config/appConfig'

jest.mock('next-intl/server', () => ({
  getTranslations: async () => (key) => key,
  getLocale: async () => 'fa',
}))

test('Webo branding uses the approved name and assets on authentication pages', async () => {
  render(await AuthLayout({ children: <p>Login form</p> }))
  expect(getAppName('fa')).toBe('وِبو')
  expect(getAppName('en')).toBe('WEBO')
  expect(screen.getByText('وِبو')).toBeVisible()
  expect(screen.getByText('Login form')).toBeVisible()
  expect(document.querySelector('img[src="/icons/webo-character-mark.svg"]')).toBeInTheDocument()
  expect(document.querySelector('img[src="/illustrations/webo-character.svg"]')).toBeInTheDocument()
})
