import { render, screen } from '@testing-library/react'
import { WorkspaceCards } from '@/components/layout/WorkspaceCards'

jest.mock('next-intl', () => ({
  useTranslations: () => (key) => key,
}))
jest.mock('@/hooks/useWebsiteContext', () => ({
  useWebsiteContext: () => ({ activeSite: { id: 'site-1', name: 'Operations Manager' } }),
}))

test('selected website first, then process manager, dedicated agents, and tasks', () => {
  render(<WorkspaceCards />)
  const links = screen.getAllByRole('link')
  expect(links.map((link) => link.getAttribute('href'))).toEqual([
    '/websites/site-1',
    '/workflows',
    '/agents/chat',
    '/seo',
    '/growth',
    '/strategy',
    '/tasks',
  ])
  expect(links[3]).toHaveTextContent('seoAgent')
  expect(links[3].querySelector('.module-art')).toHaveAttribute('data-module', 'seoAgent')
})

test('content assistant has a distinct localized name', () => {
  expect(require('../src/messages/fa.json').product.assistant).toBe('دستیار محتوا')
  expect(require('../src/messages/en.json').product.assistant).toBe('Content Assistant')
})

test('five named robots keep their distinct roles and route-specific artwork', () => {
  render(<WorkspaceCards />)
  const links = screen.getAllByRole('link')
  const expected = [
    ['arco', 'workflowAgent'],
    ['nico', 'assistant'],
    ['zumo', 'seoAgent'],
    ['rizo', 'growthAgent'],
    ['pelo', 'strategyAgent'],
  ]
  expected.forEach(([id, role], index) => {
    const link = links[index + 1]
    expect(link).toHaveTextContent('characterNames.' + id)
    expect(link.querySelector('.module-role')).toHaveTextContent(role)
    expect(link.querySelector('img')).toHaveAttribute('src', '/illustrations/team/' + id + '.svg')
  })
  expect(links[0].querySelector('[data-character]')).not.toBeInTheDocument()
  expect(links[6].querySelector('[data-character]')).not.toBeInTheDocument()
  expect(Object.values(require('../src/messages/fa.json').product.characterNames)).toEqual([
    'آرکو',
    'نیکو',
    'زومو',
    'ریزو',
    'پِلو',
  ])
})

test('tasks use the shared team board, not a sixth agent identity', () => {
  render(<WorkspaceCards />)
  const taskLink = screen.getAllByRole('link').at(-1)
  expect(taskLink.querySelector('img')).toHaveAttribute('src', '/illustrations/team/tasks.svg')
  expect(taskLink.querySelector('[data-character]')).not.toBeInTheDocument()
})
