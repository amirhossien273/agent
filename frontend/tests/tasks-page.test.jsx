import userEvent from '@testing-library/user-event'
import { render, screen } from '@testing-library/react'
import TasksPage from '@/views/tasks/TasksPage'

let mockSite = { id: 'site-a', name: 'Site A' }
const mockTasks = jest.fn(() => ({ currentData: { items: [], total: 0 } }))
jest.mock('next-intl', () => ({
  useLocale: () => 'en',
  useTranslations: () =>
    Object.assign((key, values) => (values?.site ? key + ': ' + values.site : key), {
      has: () => true,
    }),
}))
jest.mock('@/hooks/useWebsiteContext', () => ({
  useWebsiteContext: () => ({ activeSite: mockSite }),
}))
jest.mock('@/redux/hooks', () => ({ useAppDispatch: () => jest.fn(), useAppSelector: () => '' }))
jest.mock('@/api/taskApi', () => ({ useGetTasksQuery: (params) => mockTasks(params) }))
jest.mock('@/components/tasks/TasksTable', () => ({ TasksTable: () => null }))
test('tasks follow the active header site and never query all websites', async () => {
  const view = render(<TasksPage />)
  expect(screen.queryByLabelText('website')).not.toBeInTheDocument()
  expect(screen.getByRole('heading', { name: 'tasksForSite: Site A' })).toBeVisible()
  expect(mockTasks).toHaveBeenLastCalledWith(
    expect.objectContaining({ website_id: 'site-a', page: 1 }),
  )
  await userEvent.selectOptions(screen.getByLabelText('task_agent_filter'), 'seo')
  expect(mockTasks).toHaveBeenLastCalledWith(
    expect.objectContaining({ website_id: 'site-a', agent_kind: 'seo', page: 1 }),
  )
  mockSite = { id: 'site-b', name: 'Site B' }
  view.rerender(<TasksPage />)
  expect(mockTasks).toHaveBeenLastCalledWith(
    expect.objectContaining({ website_id: 'site-b', page: 1 }),
  )
  expect(screen.getByRole('heading', { name: 'tasksForSite: Site B' })).toBeVisible()
  mockTasks.mockClear()
  mockSite = undefined
  view.rerender(<TasksPage />)
  expect(mockTasks).not.toHaveBeenCalled()
  expect(screen.getByText('seo_wizard_connect_site')).toBeVisible()
})
