import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useForm } from 'react-hook-form'
import { Provider } from 'react-redux'
import { websiteApi } from '@/api/websiteApi'
import { WebsiteActions } from '@/components/websites/WebsiteActions'
import { websiteSelected } from '@/redux/slices/websiteSlice'
import { makeStore } from '@/redux/store'
import { Wizard } from '@/components/wizard/Wizard'
import { AuthGuard } from '@/guards/AuthGuard'
import { ApprovalPanel } from '@/components/agents/ApprovalPanel'
import { ContentPreview } from '@/components/contents/ContentPreview'
import { useAuth } from '@/hooks/useAuth'

const mockReplace = jest.fn()
const mockCan = jest.fn()
const mockMutate = jest.fn()

jest.mock('next-intl', () => ({
  useTranslations: (namespace) => (key, values) => {
    const message = require('../src/messages/en.json')[namespace]?.[key] ?? key
    return values ? message.replace(/\{(\w+)\}/g, (match, key) => values[key] ?? match) : message
  },
  useLocale: () => 'en',
}))
jest.mock('next/navigation', () => ({
  useRouter: () => ({ replace: (...args) => mockReplace(...args) }),
}))
jest.mock('@/hooks/useAuth', () => ({ useAuth: jest.fn() }))
jest.mock('@/hooks/useMutationDispatcher', () => ({ useMutationDispatcher: () => mockMutate }))
jest.mock('@/hooks/usePermissions', () => ({
  usePermissions: () => ({ can: (requirement) => mockCan(requirement) }),
}))

test('protected routes wait for authentication and redirect anonymous users', () => {
  useAuth.mockReturnValue({ status: 'restoring', profile: {} })
  const { rerender } = render(
    <AuthGuard>
      <p>Private workspace</p>
    </AuthGuard>,
  )
  expect(screen.queryByText('Private workspace')).not.toBeInTheDocument()
  useAuth.mockReturnValue({ status: 'anonymous', profile: {} })
  rerender(
    <AuthGuard>
      <p>Private workspace</p>
    </AuthGuard>,
  )
  expect(mockReplace).toHaveBeenCalledWith('/login')
})

test('content preview preserves Persian markup and sanitizes scripts', () => {
  const { container } = render(
    <ContentPreview html="<h2>عنوان صفحه</h2><script>alert(1)</script>" language="fa" />,
  )
  expect(screen.getByText('عنوان صفحه').parentElement).toHaveAttribute('dir', 'rtl')
  expect(container.querySelector('script')).toBeNull()
})

test('wizard validates the current step and keeps values when navigating back', async () => {
  const submitted = jest.fn()
  function Example() {
    const form = useForm({ defaultValues: { name: '' } })
    return (
      <Wizard
        form={form}
        onFinish={submitted}
        finish="Finish"
        steps={[{ title: 'Details', fields: ['name'] }, { title: 'Review' }]}
      >
        {(index) =>
          index === 0 ? (
            <label>
              Name <input {...form.register('name', { required: true })} />
            </label>
          ) : (
            <p>{form.getValues().name}</p>
          )
        }
      </Wizard>
    )
  }
  const user = userEvent.setup()
  render(<Example />)
  await user.click(screen.getByRole('button', { name: 'Continue' }))
  expect(screen.getByRole('heading', { name: 'Details' })).toBeVisible()
  await user.type(screen.getByLabelText('Name'), 'Studio')
  await user.click(screen.getByRole('button', { name: 'Continue' }))
  expect(screen.getByText('Studio')).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Back' }))
  expect(screen.getByLabelText('Name')).toHaveValue('Studio')
  await user.click(screen.getByRole('button', { name: 'Continue' }))
  await user.click(screen.getByRole('button', { name: 'Finish' }))
  expect(submitted).toHaveBeenCalledWith({ name: 'Studio' }, expect.anything())
})

test('removing a website requires confirmation and clears the selected site after success', async () => {
  const user = userEvent.setup()
  const store = makeStore()
  store.dispatch(websiteSelected('site-1'))
  const onRemoved = jest.fn()
  mockCan.mockImplementation(() => true)
  mockMutate.mockReset()
  mockMutate.mockRejectedValueOnce({ message: 'Remove failed.' }).mockResolvedValueOnce(null)
  render(
    <Provider store={store}>
      <WebsiteActions site={{ id: 'site-1', name: 'Studio Journal' }} onRemoved={onRemoved} />
    </Provider>,
  )

  screen.getByRole('button', { name: 'Actions for Studio Journal' }).focus()
  await user.keyboard('{Enter}')
  await user.click(await screen.findByRole('menuitem', { name: 'Remove website' }))
  const dialog = screen.getByRole('dialog', { name: 'Remove website' })
  expect(within(dialog).getByText(/credentials for Studio Journal/)).toBeVisible()
  expect(mockMutate).not.toHaveBeenCalled()

  await user.click(within(dialog).getByRole('button', { name: 'Remove website' }))
  await within(dialog).findByRole('alert')
  expect(store.getState().website.selectedId).toBe('site-1')
  expect(onRemoved).not.toHaveBeenCalled()

  await user.click(within(dialog).getByRole('button', { name: 'Remove website' }))
  await waitFor(() => expect(onRemoved).toHaveBeenCalledTimes(1))
  expect(mockMutate).toHaveBeenLastCalledWith(websiteApi.endpoints.removeWebsite, 'site-1')
  expect(store.getState().website.selectedId).toBe('')
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
})

test('approval requires confirmation and available actions follow the role', async () => {
  const user = userEvent.setup()
  const transition = jest.fn(async () => true)
  const task = { state: 'waiting_for_approval', cancel_requested: false }
  mockCan.mockImplementation(() => true)
  const { rerender } = render(<ApprovalPanel task={task} busy={false} onTransition={transition} />)
  await user.click(screen.getByRole('button', { name: 'Approve operations' }))
  expect(transition).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'Confirm approval' }))
  await waitFor(() => expect(transition).toHaveBeenCalledWith('approve'))
  await user.click(screen.getByRole('button', { name: 'Cancel task' }))
  expect(transition).toHaveBeenCalledWith('cancel')
  mockCan.mockImplementation(() => false)
  rerender(<ApprovalPanel task={task} busy={false} onTransition={transition} />)
  expect(screen.queryByRole('button', { name: 'Approve operations' })).not.toBeInTheDocument()
})

test('SEO findings allow only failed selections and hand off to a content agent', async () => {
  const { AuditResult } = await import('@/views/seo/SeoAuditPanel')
  const { taskApi } = await import('@/api/taskApi')
  const user = userEvent.setup()
  const store = makeStore()
  mockMutate.mockReset()
  mockMutate.mockResolvedValueOnce({ id: 'fix-task' })
  render(
    <Provider store={store}>
      <AuditResult
        taskId="audit-task"
        result={{
          remote_id: 29,
          title: 'Article',
          passed: 1,
          failed: 1,
          unknown: 1,
          findings: [
            {
              id: 'keyword',
              label: 'Target keyword',
              status: 'fail',
              reason: 'Missing keyword',
              suggestion: 'Add a relevant keyword',
            },
            {
              id: 'title',
              label: 'SEO title length',
              status: 'pass',
              reason: 'Good title',
              suggestion: '',
            },
            {
              id: 'meta_description',
              label: 'Meta description',
              status: 'unknown',
              reason: 'Not exposed',
              suggestion: '',
            },
          ],
        }}
        contentAgents={[{ id: 'content-agent', name: 'Writer' }]}
        canApprove
      />
    </Provider>,
  )
  await user.click(screen.getByText(/Article ·/))
  expect(screen.getAllByRole('checkbox')).toHaveLength(1)
  await user.click(screen.getByRole('checkbox'))
  await user.selectOptions(screen.getByLabelText('Content agent'), 'content-agent')
  await user.click(
    screen.getByRole('button', { name: 'Approve selected findings and request draft fix' }),
  )
  await waitFor(() =>
    expect(mockMutate).toHaveBeenCalledWith(taskApi.endpoints.seoHandoff, {
      id: 'audit-task',
      body: { content_agent_id: 'content-agent', remote_id: 29, criterion_ids: ['keyword'] },
    }),
  )
  expect(
    await screen.findByRole('link', { name: 'Review proposed changes before applying' }),
  ).toHaveAttribute('href', '/tasks/fix-task')
})
