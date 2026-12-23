import { render, screen } from '@testing-library/react'
import SeoPage from '@/views/seo/SeoPage'

jest.mock('next-intl', () => ({ useTranslations: () => (key) => key }))
jest.mock('@/hooks/useWebsiteContext', () => ({
  useWebsiteContext: () => ({ activeSite: { id: 'site-1', name: 'Selected site' } }),
}))
jest.mock('@/views/seo/SeoAuditPanel', () => ({
  SeoAuditPanel: ({ site }) => <p>{site.name}</p>,
}))

test('SEO agent page shows the current site audit but no legacy generated-content picker', () => {
  render(<SeoPage />)
  expect(screen.getByText('Selected site')).toBeVisible()
  expect(screen.queryByText('seo_audit_description')).not.toBeInTheDocument()
  expect(screen.queryByText('seo_wizard_legacy_reports')).not.toBeInTheDocument()
  expect(screen.queryByRole('combobox')).not.toBeInTheDocument()
})

test('Zumo is presented as a character without losing the SEO role', () => {
  render(<SeoPage />)
  expect(screen.getByRole('heading', { name: 'characterNames.zumo' })).toBeVisible()
  expect(screen.getByText('seo_agent')).toBeVisible()
  expect(document.querySelector('[data-character="zumo"]')).toHaveAttribute(
    'src',
    '/illustrations/team/zumo.svg',
  )
})
