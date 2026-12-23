import { render, screen } from '@testing-library/react'
import { ArcoSitePreparation } from '@/components/workflows/ArcoSitePreparation'
const mockQuery = jest.fn()
jest.mock('next-intl', () => ({ useTranslations: () => (key) => key }))
jest.mock('@/hooks/usePermissions', () => ({ usePermissions: () => ({ can: () => true }) }))
jest.mock('@/api/growthApi', () => ({ useGetGrowthImportQuery: (...args) => mockQuery(...args) }))
jest.mock('@/components/workflows/BrandReadiness', () => ({
  BrandReadiness: ({ site }) => <p>{site.id} brand meter</p>,
}))
test('shows independent real data prerequisites and links to the active site', () => {
  mockQuery.mockReturnValue({ currentData: null })
  const site = { id: 's1', name: 'Site', connection_status: 'connected' }
  const view = render(<ArcoSitePreparation site={site} />)
  expect(screen.getByText('arco_wordpress_ready')).toBeVisible()
  expect(screen.getByText('arco_csv_missing')).toBeVisible()
  expect(screen.getByText('arco_csv_optional_help')).toBeVisible()
  expect(screen.getByRole('link', { name: 'arco_preparation_upload_csv' })).toHaveAttribute(
    'href',
    '/growth',
  )
  expect(screen.getByText('s1 brand meter')).toBeVisible()
  mockQuery.mockReturnValue({
    currentData: { source: 'analytics', period_start: '2026-01-01', period_end: '2026-01-31' },
  })
  view.rerender(<ArcoSitePreparation site={{ ...site, id: 's2', connection_status: 'failed' }} />)
  expect(mockQuery).toHaveBeenLastCalledWith('s2', expect.anything())
  expect(screen.getByText('arco_csv_ready')).toBeVisible()
  expect(screen.getByRole('link', { name: 'arco_preparation_connection' })).toHaveAttribute(
    'href',
    '/websites/s2/edit',
  )
})
test('CSV query error is unknown rather than no file', () => {
  mockQuery.mockReturnValue({ isError: true, refetch: jest.fn() })
  render(<ArcoSitePreparation site={{ id: 'site', connection_status: 'connected' }} />)
  expect(screen.getByText('arco_preparation_unknown')).toBeVisible()
  expect(screen.queryByText('arco_csv_missing')).not.toBeInTheDocument()
})
