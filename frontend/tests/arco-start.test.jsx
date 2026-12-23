import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ArcoStart } from '@/components/workflows/ArcoStart'

const mockCreate = jest.fn()
const mockList = jest.fn()
let mockManager = true
jest.mock('@/components/workflows/BrandReadiness', () => ({ BrandReadiness: () => null }))
jest.mock('next-intl', () => ({
  useTranslations: () => (key, values) => (values?.site ? key + ': ' + values.site : key),
}))
jest.mock('@/hooks/usePermissions', () => ({ usePermissions: () => ({ can: () => mockManager }) }))
jest.mock('@/api/workflowApi', () => ({
  useGetWorkflowsQuery: (...args) => mockList(...args),
  useCreateWorkflowMutation: () => [mockCreate, {}],
  useGetWorkflowRunsQuery: () => ({ currentData: { items: [] } }),
}))
const site = { id: 'site-a', name: 'New site', connection_status: 'connected' }
beforeEach(() => {
  mockManager = true
  mockCreate.mockReset()
  mockList.mockReset()
  mockList.mockReturnValue({ currentData: { items: [], total: 0 } })
  mockCreate.mockReturnValue({ unwrap: async () => ({ id: 'workflow-1', name: 'First plan' }) })
})
const next = (user) => user.click(screen.getByRole('button', { name: 'nextStep' }))

test('launch onboarding proposes strategy first and does not create anything before review', async () => {
  const user = userEvent.setup()
  render(<ArcoStart site={site} initiallyOpen />)
  expect(screen.getByText('arco_goal_question: New site')).toBeVisible()
  expect(screen.getByRole('button', { name: 'nextStep' })).toBeDisabled()
  await user.click(screen.getByRole('button', { name: /arco_goal_launch/ }))
  await next(user)
  expect(screen.getByRole('button', { name: /arco_strategy_first/ })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  expect(screen.queryByText('arco_step_seo')).not.toBeInTheDocument()
  await next(user)
  expect(screen.getByRole('button', { name: 'workflow_every_0' })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  await next(user)
  expect(mockCreate).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'arco_confirm' }))
  await waitFor(() =>
    expect(mockCreate).toHaveBeenCalledWith(
      expect.objectContaining({
        site: 'site-a',
        key: 'arco-first-site-a',
        body: expect.objectContaining({
          run_audit: false,
          interval_days: 0,
          run_growth: false,
          goal: 'arco_goal_launch_text',
        }),
      }),
    ),
  )
  expect(screen.getByText('arco_created')).toBeVisible()
})

test('dashboard offers editable SEO plan for a connected site, with weekly recommendation', async () => {
  const user = userEvent.setup()
  render(<ArcoStart site={site} />)
  await user.click(screen.getByRole('button', { name: 'arco_start' }))
  await user.click(screen.getByRole('button', { name: /arco_goal_visibility/ }))
  await user.clear(screen.getByLabelText('workflow_goal_input'))
  await user.type(screen.getByLabelText('workflow_goal_input'), 'Improve landing pages')
  await next(user)
  expect(screen.getByText('arco_step_seo')).toBeVisible()
  await next(user)
  expect(screen.getByRole('button', { name: 'workflow_every_7' })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  await user.click(screen.getByRole('button', { name: 'workflow_every_0' }))
  await user.click(screen.getByRole('button', { name: /workflow_policy_drafts/ }))
  await next(user)
  await user.click(screen.getByRole('button', { name: 'arco_confirm' }))
  await waitFor(() =>
    expect(mockCreate).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          run_audit: true,
          interval_days: 0,
          goal: 'Improve landing pages',
          approval_policy: 'drafts',
        }),
      }),
    ),
  )
})

test('existing workflows, lack of permission, and skip never create a new workflow', async () => {
  mockList.mockReturnValue({ currentData: { items: [{ id: 'existing' }], total: 1 } })
  const view = render(<ArcoStart site={site} />)
  expect(screen.queryByRole('button', { name: 'arco_start' })).not.toBeInTheDocument()
  mockList.mockReturnValue({ currentData: { items: [], total: 0 } })
  mockManager = false
  view.rerender(<ArcoStart site={site} />)
  expect(mockList).toHaveBeenLastCalledWith(expect.anything(), { skip: true })
  expect(screen.queryByRole('button', { name: 'arco_start' })).not.toBeInTheDocument()
  mockManager = true
  const onSkip = jest.fn()
  view.unmount()
  render(<ArcoStart site={site} initiallyOpen onSkip={onSkip} />)
  await userEvent.click(screen.getByRole('button', { name: 'arco_skip' }))
  expect(onSkip).toHaveBeenCalled()
  expect(mockCreate).not.toHaveBeenCalled()
})
