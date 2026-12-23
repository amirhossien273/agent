import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ArcoSuggestions } from '@/components/workflows/ArcoSuggestions'

const mockQuery = jest.fn()
const mockActivate = jest.fn()
jest.mock('next-intl', () => ({ useTranslations: () => (key) => key }))
jest.mock('@/api/workflowApi', () => ({
  useGetWorkflowRecommendationsQuery: (...args) => mockQuery(...args),
  useActivateWorkflowRecommendationMutation: () => [mockActivate, {}],
}))
const site = { id: 'site-one', name: 'Site One' }
const recommendation = {
  id: 'aaaaaaaaaaaaaaaaaaaaaaaa',
  kind: 'seo',
  evidence: {
    brand_name: 'Actual brand',
    readiness_stage: 'growth',
    readiness_at: '2026-01-01',
    has_audience: true,
  },
  configuration: {
    name: 'Weekly SEO',
    goal: 'Improve visibility',
    audience: 'Customers',
    run_audit: true,
    run_growth: false,
    interval_days: 7,
    item_count: 5,
    approval_policy: 'review',
  },
}
beforeEach(() => {
  mockQuery.mockReset()
  mockActivate.mockReset()
  mockQuery.mockReturnValue({
    currentData: { status: 'ready', items: [recommendation] },
    refetch: jest.fn(),
  })
})

test('suggested plan uses actual site evidence and waits for explicit activation', async () => {
  const onCreated = jest.fn()
  mockActivate.mockReturnValue({ unwrap: async () => ({ id: 'created' }) })
  render(<ArcoSuggestions site={site} onClose={jest.fn()} onCreated={onCreated} />)
  const user = userEvent.setup()
  expect(screen.getByText('Actual brand')).toBeVisible()
  expect(screen.getByText('arco_reason_seo')).toBeVisible()
  expect(mockQuery).toHaveBeenCalledWith(site.id, expect.anything())
  expect(mockActivate).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'arco_suggestion_review' }))
  expect(screen.getByText('Improve visibility')).toBeVisible()
  expect(screen.getByText('arco_step_seo')).toBeVisible()
  expect(mockActivate).not.toHaveBeenCalled()
  await user.selectOptions(screen.getByLabelText('workflow_policy_question'), 'drafts')
  await user.click(screen.getByRole('button', { name: 'arco_confirm' }))
  await waitFor(() =>
    expect(mockActivate).toHaveBeenCalledWith(
      expect.objectContaining({
        site: site.id,
        recommendationId: recommendation.id,
        approvalPolicy: 'drafts',
      }),
    ),
  )
  expect(onCreated).toHaveBeenCalledWith('created')
})

test('stale suggestions cannot silently create a different plan', async () => {
  mockActivate.mockReturnValue({
    unwrap: async () => {
      throw { code: 'recommendation_changed' }
    },
  })
  render(<ArcoSuggestions site={site} onClose={jest.fn()} onCreated={jest.fn()} />)
  const user = userEvent.setup()
  await user.click(screen.getByRole('button', { name: 'arco_suggestion_review' }))
  await user.click(screen.getByRole('button', { name: 'arco_confirm' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('arco_suggestion_changed')
})

test('active workflow explains why suggestions are not offered', () => {
  mockQuery.mockReturnValue({ currentData: { status: 'active_workflow', items: [] } })
  render(<ArcoSuggestions site={site} onClose={jest.fn()} onCreated={jest.fn()} />)
  expect(screen.getByText('arco_suggestion_active')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'arco_suggestion_review' })).not.toBeInTheDocument()
})
