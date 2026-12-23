import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import GrowthPage from '@/views/growth/GrowthPage'

const mockUpload = jest.fn()
const mockStart = jest.fn()
jest.mock('next-intl', () => ({ useTranslations: () => (key) => key }))
jest.mock('@/hooks/useWebsiteContext', () => ({
  useWebsiteContext: () => ({ activeSite: { id: 'site-1', name: 'Selected website' } }),
}))
jest.mock('@/hooks/usePermissions', () => ({ usePermissions: () => ({ can: () => true }) }))
jest.mock('@/api/taskApi', () => ({ useGetTaskQuery: () => ({}) }))
jest.mock('@/api/growthApi', () => ({
  useGetGrowthConnectionQuery: () => ({ currentData: { configured: false } }),
  useGetGrowthImportQuery: () => ({ currentData: null }),
  useUploadGrowthImportMutation: () => [mockUpload, {}],
  useSaveGrowthConnectionMutation: () => [jest.fn(), {}],
  useDisconnectGrowthMutation: () => [jest.fn(), {}],
  useStartGrowthMutation: () => [mockStart, {}],
  useGetGrowthReportsQuery: () => ({ currentData: { items: [], total: 0 }, refetch: jest.fn() }),
}))

test('CSV import and analysis do not require a Google account', async () => {
  mockUpload.mockReturnValue({
    unwrap: async () => ({
      id: 'import-1',
      source: 'search_console',
      period_start: '2026-01-01',
      period_end: '2026-01-07',
    }),
  })
  mockStart.mockReturnValue({ unwrap: async () => ({ id: 'report-task' }) })
  render(<GrowthPage />)
  const user = userEvent.setup()
  expect(screen.queryByLabelText('growth_credential')).not.toBeInTheDocument()
  await user.type(screen.getByLabelText('growth_csv_start'), '2026-01-01')
  await user.type(screen.getByLabelText('growth_csv_end'), '2026-01-07')
  await user.upload(
    screen.getByLabelText('growth_csv_current'),
    new File(['Top pages,Clicks,Impressions,CTR,Position\n/about,5,50,10%,9'], 'report.csv', {
      type: 'text/csv',
    }),
  )
  await user.click(screen.getByRole('button', { name: 'growth_csv_upload' }))
  await waitFor(() => expect(mockUpload).toHaveBeenCalled())
  expect(mockUpload.mock.calls[0][0].body.get('source')).toBe('search_console')
  await user.click(screen.getByRole('button', { name: 'growth_csv_analyze' }))
  await waitFor(() =>
    expect(mockStart).toHaveBeenCalledWith(
      expect.objectContaining({ site: 'site-1', importId: 'import-1' }),
    ),
  )
})
