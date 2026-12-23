import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import GrowthPage from '@/views/growth/GrowthPage'

const mockUpload = jest.fn()
const mockStart = jest.fn()
let mockLatest = null
jest.mock('next-intl', () => ({ useTranslations: () => (key) => key }))
jest.mock('@/hooks/useWebsiteContext', () => ({
  useWebsiteContext: () => ({ activeSite: { id: 'site-1', name: 'Selected website' } }),
}))
jest.mock('@/hooks/usePermissions', () => ({ usePermissions: () => ({ can: () => true }) }))
jest.mock('@/api/taskApi', () => ({ useGetTaskQuery: () => ({}) }))
jest.mock('@/api/growthApi', () => ({
  useGetGrowthConnectionQuery: () => ({ currentData: { configured: false } }),
  useGetGrowthImportQuery: () => ({ currentData: mockLatest }),
  useUploadGrowthImportMutation: () => [mockUpload, {}],
  useSaveGrowthConnectionMutation: () => [jest.fn(), {}],
  useDisconnectGrowthMutation: () => [jest.fn(), {}],
  useStartGrowthMutation: () => [mockStart, {}],
  useGetGrowthReportsQuery: () => ({ currentData: { items: [], total: 0 }, refetch: jest.fn() }),
}))

beforeEach(() => {
  mockUpload.mockReset()
  mockStart.mockReset()
  mockLatest = null
})
const next = (user) => user.click(screen.getByRole('button', { name: 'nextStep' }))
const back = (user) => user.click(screen.getByRole('button', { name: 'previousStep' }))
const file = (name = 'report.csv') =>
  new File(['Top pages,Clicks,Impressions,CTR,Position\n/about,5,50,10%,9'], name, {
    type: 'text/csv',
  })

test('CSV wizard requires confirmation and preserves choices on back without Google account', async () => {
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
  expect(screen.queryByLabelText('growth_csv_start')).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'nextStep' })).toBeDisabled()
  await user.click(screen.getByRole('button', { name: /Google Search Console/ }))
  await next(user)
  await user.type(screen.getByLabelText('growth_csv_start'), '2026-01-01')
  await user.type(screen.getByLabelText('growth_csv_end'), '2026-01-07')
  await next(user)
  await user.upload(
    screen.getByLabelText('growth_csv_current'),
    new File(['Top pages,Clicks,Impressions,CTR,Position\n/about,5,50,10%,9'], 'report.csv', {
      type: 'text/csv',
    }),
  )
  await next(user)
  await user.click(screen.getByRole('button', { name: /growth_wizard_compare_step/ }))
  expect(screen.getByRole('button', { name: 'nextStep' })).toBeDisabled()
  await user.upload(screen.getByLabelText('growth_csv_previous'), file('previous.csv'))
  await back(user)
  expect(screen.getByText('report.csv')).toBeInTheDocument()
  await next(user)
  expect(screen.getByText('previous.csv')).toBeInTheDocument()
  await next(user)
  expect(mockUpload).not.toHaveBeenCalled()
  expect(mockStart).not.toHaveBeenCalled()
  expect(screen.getByText('previous.csv')).toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'growth_csv_analyze' }))
  await waitFor(() => expect(mockUpload).toHaveBeenCalled())
  expect(mockUpload.mock.calls[0][0].body.get('source')).toBe('search_console')
  expect(mockUpload.mock.calls[0][0].body.get('previous').name).toBe('previous.csv')
  await waitFor(() =>
    expect(mockStart).toHaveBeenCalledWith(
      expect.objectContaining({ site: 'site-1', importId: 'import-1' }),
    ),
  )
})

test('saved CSV has a short review path, and report history does not reset wizard', async () => {
  mockLatest = {
    id: 'existing',
    source: 'analytics',
    period_start: '2026-01-01',
    period_end: '2026-01-07',
  }
  mockStart.mockReturnValue({ unwrap: async () => ({ id: 'report-task' }) })
  render(<GrowthPage />)
  const user = userEvent.setup()
  await user.click(screen.getByRole('button', { name: /growth_csv_latest/ }))
  await next(user)
  await user.click(screen.getByRole('button', { name: /seo_audit_history/ }))
  expect(screen.getByRole('dialog')).toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'seo_history_close' }))
  expect(screen.getByText('growth_wizard_review_question')).toBeInTheDocument()
  expect(mockStart).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'growth_csv_analyze' }))
  await waitFor(() =>
    expect(mockStart).toHaveBeenCalledWith(
      expect.objectContaining({ site: 'site-1', importId: 'existing' }),
    ),
  )
  expect(mockUpload).not.toHaveBeenCalled()
})
