import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { SeoAuditPanel } from '@/views/seo/SeoAuditPanel'
import { taskApi } from '@/api/taskApi'

const mockMutate = jest.fn()
const mockHistory = jest.fn(() => ({}))
const mockDetail = jest.fn(() => ({}))
jest.mock('next-intl', () => ({ useTranslations: () => (key) => key }))
jest.mock('@/hooks/usePermissions', () => ({ usePermissions: () => ({ can: () => true }) }))
jest.mock('@/hooks/useMutationDispatcher', () => ({ useMutationDispatcher: () => mockMutate }))
jest.mock('@/hooks/useAction', () => ({ useAction: () => ({ busy: false, run: (fn) => fn() }) }))
jest.mock('@/api/agentApi', () => ({ useGetAgentsQuery: () => ({ currentData: { items: [] } }) }))
jest.mock('@/api/taskApi', () => ({
  taskApi: { endpoints: { enqueueTask: 'enqueue', seoHandoff: 'handoff' } },
  useGetTaskQuery: (id) => mockDetail(id),
  useGetTasksQuery: () => mockHistory(),
  useGetSeoReportsQuery: () => ({}),
}))
jest.mock('@/api/websiteApi', () => ({
  websiteApi: { endpoints: { updateSeoCriteria: 'criteria' } },
  useGetSeoTargetsQuery: ({ page }) => ({
    currentData: {
      items:
        page === 2
          ? [{ id: 30, title: { rendered: 'Other page' }, link: 'https://example.com/other' }]
          : [{ id: 29, title: { rendered: 'Test page' }, link: 'https://example.com/test' }],
      pages: 2,
    },
  }),
}))

test('SEO page starts a first audit without choosing or creating an agent manually', async () => {
  mockMutate.mockResolvedValueOnce({ id: 'audit' })
  render(<SeoAuditPanel site={{ id: 'site-1', seo_criteria: [] }} />)
  expect(screen.queryByText('seo_wizard_intro')).not.toBeInTheDocument()
  expect(screen.queryByText('seo_audit_description')).not.toBeInTheDocument()
  expect(screen.queryByLabelText('seo_agent')).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'create_seo_agent' })).not.toBeInTheDocument()
  expect(screen.queryByLabelText('seo_audit_keyword')).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'seo_audit_run' })).not.toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'nextStep' }))
  expect(screen.getByRole('button', { name: 'nextStep' })).toBeDisabled()
  await userEvent.click(screen.getByRole('button', { name: /seo_audit_all/ }))
  await userEvent.click(screen.getByRole('button', { name: 'nextStep' }))
  expect(screen.getByLabelText('seo_audit_keyword')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'nextStep' }))
  await userEvent.click(screen.getByRole('button', { name: 'nextStep' }))
  expect(mockMutate).not.toHaveBeenCalled()
  await userEvent.click(screen.getByRole('button', { name: 'seo_audit_run' }))
  await waitFor(() => {
    expect(mockMutate).toHaveBeenCalledWith(
      taskApi.endpoints.enqueueTask,
      expect.objectContaining({
        body: {
          action: 'seo_audit',
          website_id: 'site-1',
          parameters: { collection: 'pages', remote_ids: null, keyword: '', custom_criteria: [] },
        },
      }),
    )
  })
})

test('wizard remembers a single item target and extra criteria when going back', async () => {
  mockMutate.mockReset()
  mockMutate.mockResolvedValueOnce({ custom_criteria: ['Check examples'] })
  mockMutate.mockResolvedValueOnce({ id: 'audit' })
  render(<SeoAuditPanel site={{ id: 'site-1', name: 'Test site', seo_criteria: [] }} />)
  const user = userEvent.setup()
  await user.click(screen.getByRole('button', { name: /seo_audit_posts/ }))
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  expect(screen.getByRole('button', { name: /Test page/ })).toBeVisible()
  expect(screen.queryByLabelText('seo_audit_search')).not.toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: /Test page/ }))
  await user.click(screen.getByRole('button', { name: 'seo_audit_next' }))
  await user.click(screen.getByRole('button', { name: /Other page/ }))
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  await user.type(screen.getByLabelText('seo_audit_keyword'), 'SEO')
  await user.click(screen.getByRole('button', { name: 'previousStep' }))
  expect(screen.getByRole('button', { name: /Other page/ })).toHaveAttribute('aria-pressed', 'true')
  await user.click(screen.getByRole('button', { name: 'seo_audit_previous' }))
  expect(screen.getByRole('button', { name: /Test page/ })).toHaveAttribute('aria-pressed', 'true')
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  expect(screen.getByLabelText('seo_audit_keyword')).toHaveValue('SEO')
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  await user.type(screen.getByLabelText('seo_wizard_add_criterion'), 'Check examples')
  expect(screen.getByRole('button', { name: 'nextStep' })).toBeDisabled()
  await user.click(screen.getByRole('button', { name: 'seo_wizard_add' }))
  await user.click(screen.getByRole('button', { name: 'nextStep' }))
  expect(mockMutate).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'seo_audit_run' }))
  await waitFor(() => {
    expect(mockMutate).toHaveBeenNthCalledWith(1, 'criteria', {
      id: 'site-1',
      body: { custom_criteria: ['Check examples'] },
    })
    expect(mockMutate).toHaveBeenNthCalledWith(
      2,
      'enqueue',
      expect.objectContaining({
        body: {
          action: 'seo_audit',
          website_id: 'site-1',
          parameters: {
            collection: 'posts',
            remote_ids: [29, 30],
            keyword: 'SEO',
            custom_criteria: ['Check examples'],
          },
        },
      }),
    )
  })
})

test('previous reports open in a separate panel without interrupting the wizard', async () => {
  mockHistory.mockReturnValue({
    currentData: {
      items: [
        {
          id: 'old-audit',
          action: 'seo_audit',
          state: 'completed',
          created_at: '2026-03-01T10:00:00Z',
        },
      ],
    },
  })
  mockDetail.mockImplementation((id) =>
    id === 'old-audit'
      ? { currentData: { id, website_id: 'site-1', state: 'completed', result: {} } }
      : {},
  )
  render(<SeoAuditPanel site={{ id: 'site-1', name: 'Test site', seo_criteria: [] }} />)
  const user = userEvent.setup()
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: /seo_audit_posts/ }))
  await user.click(screen.getByRole('button', { name: 'seo_audit_history' }))
  const panel = await screen.findByRole('dialog', { name: 'seo_audit_history' })
  expect(panel).toBeVisible()
  await user.click(screen.getByRole('button', { name: /completed/ }))
  expect(await screen.findByRole('link', { name: 'old-audi' })).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'seo_history_close' }))
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: /seo_audit_posts/ })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  expect(screen.queryByRole('link', { name: 'old-audi' })).not.toBeInTheDocument()
  mockHistory.mockReturnValue({})
  mockDetail.mockReturnValue({})
})
