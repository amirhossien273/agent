import Link from 'next/link'
import { useCopy } from '@/i18n/useCopy'
import { routes } from '@/constants/routes'
import { AgentAvatar } from '@/components/agents/AgentCharacter'

export function WorkflowRunReport({ run }) {
  const copy = useCopy()
  const report = run.report
  if (!report || !report.next_action) return null
  return (
    <section className="card stack">
      <div className="agent-heading">
        <AgentAvatar agent="workflowAgent" size={60} />
        <div>
          <h3>{copy('workflow_report_title')}</h3>
          <p className="muted">{copy('workflow_next_' + report.next_action)}</p>
        </div>
      </div>
      <dl className="wizard-review">
        {report.audited_pages != null && (
          <div>
            <dt>{copy('workflow_report_audited')}</dt>
            <dd>{report.audited_pages}</dd>
          </div>
        )}
        <div>
          <dt>{copy('workflow_report_planned')}</dt>
          <dd>{report.planned}</dd>
        </div>
        <div>
          <dt>{copy('workflow_report_assigned')}</dt>
          <dd>{report.assigned}</dd>
        </div>
        <div>
          <dt>{copy('workflow_report_completed')}</dt>
          <dd>{report.completed}</dd>
        </div>
        <div>
          <dt>{copy('workflow_report_drafts')}</dt>
          <dd>{report.drafts_completed}</dd>
        </div>
        <div>
          <dt>{copy('workflow_report_failed')}</dt>
          <dd>{report.failed}</dd>
        </div>
        {report.awaiting_approval > 0 && (
          <div>
            <dt>{copy('workflow_report_approval')}</dt>
            <dd>{report.awaiting_approval}</dd>
          </div>
        )}
        {report.growth_period && (
          <div>
            <dt>{copy('growth_csv_snapshot')}</dt>
            <dd dir="ltr">{report.growth_period.join(' – ')}</dd>
          </div>
        )}
      </dl>
      {report.previous_strategy_id && <p className="muted">{copy('workflow_report_continuity')}</p>}
      {report.strategy_summary && <p dir="auto">{report.strategy_summary}</p>}
      {report.growth_findings?.length > 0 && (
        <ul>
          {report.growth_findings.map((item, index) => (
            <li key={index}>
              <bdi>{item.page || copy('growth_whole_site')}</bdi> ·{' '}
              {copy('growth_metric_' + item.metric)} · {copy('growth_direction_' + item.direction)}
              {item.change_percent != null ? ' · ' + item.change_percent + '%' : ''}
            </li>
          ))}
        </ul>
      )}
      {report.pending_titles?.length > 0 && (
        <details>
          <summary>{copy('workflow_report_remaining')}</summary>
          <ul>
            {report.pending_titles.map((title, index) => (
              <li key={index} dir="auto">
                {title}
              </li>
            ))}
          </ul>
          {run.state !== 'review' && (
            <Link className="text-link" href={routes.strategy}>
              {copy('strategy_agent')}
            </Link>
          )}
        </details>
      )}
    </section>
  )
}
