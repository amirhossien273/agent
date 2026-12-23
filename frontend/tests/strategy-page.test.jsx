import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import StrategyPage from '@/views/strategy/StrategyPage'

const mockStart = jest.fn()
const mockApprove = jest.fn()
const mockTask = jest.fn(() => ({}))
const mockDetail = jest.fn(() => ({}))
let mockSite = { id: 'site-1', name: 'Selected website' }
jest.mock('next-intl', () => ({
  useTranslations: () => (key, values) => (values?.site ? key + ': ' + values.site : key),
}))
jest.mock('@/hooks/useWebsiteContext', () => ({
  useWebsiteContext: () => ({ activeSite: mockSite }),
}))
jest.mock('@/hooks/usePermissions', () => ({ usePermissions: () => ({ can: () => true }) }))
jest.mock('@/api/taskApi', () => ({
  useGetTaskQuery: (id) => mockTask(id),
  useGetTasksQuery: () => ({
    currentData: { items: [{ id: 'audit-123', created_at: '2026-03-01T10:00:00Z' }] },
  }),
}))
jest.mock('@/api/strategyApi', () => ({
  useGetStrategiesQuery: () => ({
    currentData: {
      items: [{ id: 'plan', goal: 'Previous plan', created_at: '2026-03-01T10:00:00Z' }],
      total: 1,
    },
  }),
  useGetStrategyQuery: (id) => mockDetail(id),
  useStartStrategyMutation: () => [mockStart, {}],
  useApproveStrategyMutation: () => [mockApprove, {}],
}))

test('strategy wizard queues only after review and sends selected audit', async () => {
  mockStart.mockReturnValue({ unwrap: async () => ({ id: 'task-1' }) })
  render(<StrategyPage />)
  const user = userEvent.setup()
  expect(screen.getByRole('button', { name: 'nextStep' })).toBeDisabled()
  await user.type(screen.getByLabelText('strategy_goal'), 'Increase awareness')
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  expect(screen.getByRole('button', { name: 'nextStep' })).not.toBeDisabled()
  await user.selectOptions(screen.getByLabelText('strategy_choose_report'), 'audit-123')
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  await user.selectOptions(screen.getByLabelText('strategy_count'), '8')
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  expect(mockStart).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'strategy_create' }))
  await waitFor(() =>
    expect(mockStart).toHaveBeenCalledWith(
      expect.objectContaining({
        site: 'site-1',
        body: expect.objectContaining({
          audit_task_id: 'audit-123',
          goal: 'Increase awareness',
          item_count: 8,
        }),
      }),
    ),
  )
})

test('prior strategy requires selecting proposals before approval', async () => {
  mockDetail.mockReturnValue({
    currentData: {
      id: 'plan',
      website_id: 'site-1',
      goal: 'Previous plan',
      summary: 'A plan',
      audit_task_id: 'audit-123',
      source_report_ids: ['report-1'],
      items: [
        {
          id: 'item-1',
          title: 'Topic',
          priority: 'high',
          keyword: 'Topic',
          objective: 'Teach',
          rationale: 'Evidence',
          brief: 'Outline',
          source_report_ids: ['report-1'],
        },
      ],
    },
  })
  mockApprove.mockReturnValue({ unwrap: async () => ({}) })
  render(<StrategyPage />)
  const user = userEvent.setup()
  await user.click(screen.getByRole('button', { name: 'strategy_history' }))
  await user.click(screen.getByRole('button', { name: /Previous plan/ }))
  const approve = screen.getByRole('button', { name: 'strategy_approve' })
  expect(approve).toBeDisabled()
  await user.click(screen.getByRole('checkbox', { name: 'strategy_select' }))
  await user.click(approve)
  expect(mockApprove).toHaveBeenCalledWith({ id: 'plan', itemIds: ['item-1'] })
})

test('goal comes first and strategy can start without manually selecting an audit', async () => {
  mockStart.mockClear()
  mockStart.mockReturnValue({ unwrap: async () => ({ id: 'new-task' }) })
  render(<StrategyPage />)
  const user = userEvent.setup()
  expect(screen.queryByLabelText('strategy_choose_report')).not.toBeInTheDocument()
  await user.type(screen.getByLabelText('strategy_goal'), 'Launch a new website')
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  expect(screen.getByLabelText('strategy_choose_report')).toHaveValue('')
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  await user.click(screen.getByRole('button', { name: 'strategy_create' }))
  await waitFor(() =>
    expect(mockStart).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({ audit_task_id: null, goal: 'Launch a new website' }),
      }),
    ),
  )
})

test('goal question follows the site selected in the header', () => {
  const view = render(<StrategyPage />)
  expect(
    screen.getByRole('heading', { name: 'strategy_goal_for_site: Selected website' }),
  ).toBeVisible()
  mockSite = { id: 'site-2', name: 'Another website' }
  view.rerender(<StrategyPage />)
  expect(
    screen.getByRole('heading', { name: 'strategy_goal_for_site: Another website' }),
  ).toBeVisible()
  mockSite = { id: 'site-1', name: 'Selected website' }
})
