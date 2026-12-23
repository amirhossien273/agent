import { render, screen } from '@testing-library/react'
import { WorkflowRunReport } from '@/components/workflows/WorkflowRunReport'
jest.mock('next-intl', () => ({ useTranslations: () => (key) => key }))
test('Arco report shows actual completed drafts, prior context and remaining review work', () => {
  render(
    <WorkflowRunReport
      run={{
        state: 'completed',
        report: {
          next_action: 'review_remaining',
          planned: 3,
          assigned: 2,
          completed: 2,
          drafts_completed: 2,
          failed: 0,
          pending_titles: ['Existing page'],
          previous_strategy_id: 'prior',
          strategy_summary: 'New page drafts',
        },
      }}
    />,
  )
  expect(screen.getByText('workflow_next_review_remaining')).toBeVisible()
  expect(screen.getByText('workflow_report_continuity')).toBeVisible()
  expect(screen.getByText('Existing page')).toBeInTheDocument()
  expect(screen.getByText('New page drafts')).toBeVisible()
})
