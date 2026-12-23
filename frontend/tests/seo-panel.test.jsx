import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { SeoAuditPanel } from '@/views/seo/SeoAuditPanel'
import { taskApi } from '@/api/taskApi'

const mockMutate = jest.fn()
jest.mock('next-intl', () => ({ useTranslations: () => (key) => key }))
jest.mock('@/hooks/usePermissions', () => ({ usePermissions: () => ({ can: () => true }) }))
jest.mock('@/hooks/useMutationDispatcher', () => ({ useMutationDispatcher: () => mockMutate }))
jest.mock('@/hooks/useAction', () => ({ useAction: () => ({ busy: false, run: (fn) => fn() }) }))
jest.mock('@/api/agentApi', () => ({ useGetAgentsQuery: () => ({ currentData: { items: [] } }) }))
jest.mock('@/api/taskApi', () => ({
  taskApi: { endpoints: { enqueueTask: 'enqueue', seoHandoff: 'handoff' } },
  useGetTaskQuery: () => ({}),
  useGetTasksQuery: () => ({}),
  useGetSeoReportsQuery: () => ({}),
}))
jest.mock('@/api/websiteApi', () => ({
  websiteApi: { endpoints: { updateSeoCriteria: 'criteria' } },
  useGetWebsiteCollectionQuery: () => ({ currentData: { items: [], pages: 1 } }),
}))

test('SEO page starts a first audit without choosing or creating an agent manually', async () => {
  mockMutate.mockResolvedValueOnce({ id: 'audit' })
  render(<SeoAuditPanel site={{ id: 'site-1', seo_criteria: [] }} />)
  expect(screen.queryByLabelText('seo_agent')).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'create_seo_agent' })).not.toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'seo_audit_run' }))
  await waitFor(() => {
    expect(mockMutate).toHaveBeenCalledWith(
      taskApi.endpoints.enqueueTask,
      expect.objectContaining({
        body: {
          action: 'seo_audit',
          website_id: 'site-1',
          parameters: { collection: 'pages', remote_id: null, keyword: '', custom_criteria: [] },
        },
      }),
    )
  })
})
