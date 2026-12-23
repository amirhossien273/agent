import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import WorkflowPage from '@/views/workflow/WorkflowPage'

const mockCreate = jest.fn()
const mockPatch = jest.fn()
const mockApprove = jest.fn()
const mockList = jest.fn(() => ({ currentData: { items: [], total: 0 } }))
jest.mock('@/components/workflows/ArcoSitePreparation', () => ({ ArcoSitePreparation: () => null }))
jest.mock('@/components/workflows/ArcoSuggestions', () => ({ ArcoSuggestions: () => null }))
jest.mock('next-intl', () => ({ useTranslations: () => (key) => key }))
jest.mock('@/hooks/useWebsiteContext', () => ({
  useWebsiteContext: () => ({ activeSite: { id: 'site-1', name: 'Selected website' } }),
}))
jest.mock('@/hooks/usePermissions', () => ({ usePermissions: () => ({ can: () => true }) }))
jest.mock('@/api/strategyApi', () => ({ useGetStrategyQuery: () => ({}) }))
jest.mock('@/api/workflowApi', () => ({
  useGetWorkflowsQuery: () => mockList(),
  useGetWorkflowRunsQuery: () => ({}),
  useCreateWorkflowMutation: () => [mockCreate, {}],
  usePatchWorkflowMutation: () => [mockPatch, {}],
  useApproveWorkflowMutation: () => [mockApprove, {}],
}))

test('weekly process is only created after final review', async () => {
  mockCreate.mockReturnValue({ unwrap: async () => ({ id: 'workflow-1' }) })
  render(<WorkflowPage />)
  const user = userEvent.setup()
  await user.click(screen.getByRole('button', { name: 'workflow_new' }))
  await user.type(screen.getByLabelText('workflow_name'), 'Weekly SEO')
  await user.type(screen.getByLabelText('workflow_goal_input'), 'Improve traffic')
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  await user.click(screen.getByRole('button', { name: 'workflow_every_7' }))
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  expect(screen.getByRole('checkbox', { name: 'workflow_run_audit' })).toBeChecked()
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  expect(mockCreate).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'workflow_create' }))
  await waitFor(() =>
    expect(mockCreate).toHaveBeenCalledWith(
      expect.objectContaining({
        site: 'site-1',
        body: expect.objectContaining({
          name: 'Weekly SEO',
          goal: 'Improve traffic',
          interval_days: 7,
          run_audit: true,
        }),
      }),
    ),
  )
})

test('connection failures are rendered as a recoverable message instead of an empty page', async () => {
  const refetch = jest.fn()
  mockList.mockReturnValueOnce({
    isError: true,
    error: { status: 502, code: 'wordpress_connection' },
    refetch,
  })
  render(<WorkflowPage />)
  expect(screen.getByRole('alert')).toHaveTextContent('workflow_wordpress_error')
  expect(screen.queryByText('workflow_empty')).not.toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'workflow_retry' }))
  expect(refetch).toHaveBeenCalledTimes(1)
})
