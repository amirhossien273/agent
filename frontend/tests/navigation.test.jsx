import { render, screen } from '@testing-library/react'
import { WorkspaceCards } from '@/components/layout/WorkspaceCards'

jest.mock('next-intl', () => ({
  useTranslations: () => (key) => key,
}))
jest.mock('@/hooks/useWebsiteContext', () => ({
  useWebsiteContext: () => ({ activeSite: { id: 'site-1', name: 'Operations Manager' } }),
}))

test('SEO agent is accessible between assistant and website cards', () => {
  render(<WorkspaceCards />)
  const links = screen.getAllByRole('link')
  expect(links.map((link) => link.getAttribute('href'))).toEqual([
    '/agents/chat',
    '/seo',
    '/strategy',
    '/workflows',
    '/websites/site-1',
    '/tasks',
  ])
  expect(links[1]).toHaveTextContent('seoAgent')
  expect(links[1].querySelector('.module-art')).toHaveAttribute('data-module', 'seoAgent')
})

test('content assistant has a distinct localized name', () => {
  expect(require('../src/messages/fa.json').product.assistant).toBe('دستیار محتوا')
  expect(require('../src/messages/en.json').product.assistant).toBe('Content Assistant')
})
