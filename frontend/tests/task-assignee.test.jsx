import { render, screen } from '@testing-library/react'
import { TaskAssignee } from '@/components/tasks/TasksTable'

jest.mock('next-intl', () => ({ useTranslations: () => (key) => key }))
jest.mock('@/api/taskApi', () => ({ useGetTaskQuery: () => ({}) }))

test('assigned robot is based on actual agent kind, not task action', () => {
  const { rerender } = render(
    <TaskAssignee row={{ agent_id: 'a', agent_kind: 'seo', action: 'agent' }} />,
  )
  expect(screen.getByText('characterNames.zumo')).toBeVisible()
  expect(document.querySelector('[data-character="zumo"]')).toBeInTheDocument()
  rerender(
    <TaskAssignee row={{ agent_id: 'a', agent_kind: 'content', action: 'seo_remediation' }} />,
  )
  expect(screen.getByText('characterNames.nico')).toBeVisible()
  rerender(<TaskAssignee row={{ agent_id: 'unknown' }} />)
  expect(screen.getByText('task_agent_unknown')).toBeVisible()
  rerender(<TaskAssignee row={{ agent_id: null }} />)
  expect(screen.getByText('task_no_agent')).toBeVisible()
})
