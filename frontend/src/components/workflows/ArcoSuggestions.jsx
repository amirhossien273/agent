'use client'

import { useState, useRef } from 'react'
import { useCopy } from '@/i18n/useCopy'
import {
  useGetWorkflowRecommendationsQuery,
  useActivateWorkflowRecommendationMutation,
} from '@/api/workflowApi'
import { AgentAvatar } from '@/components/agents/AgentCharacter'
import { Button } from '@/components/ui/Button'
import { WizardReview } from '@/components/wizard/Wizard'

function Evidence({ evidence }) {
  const copy = useCopy()
  return (
    <div className="stack muted small">
      <p>
        {copy('brand_group_name')}: <bdi>{evidence.brand_name}</bdi> ·{' '}
        {copy(evidence.has_audience ? 'arco_evidence_audience' : 'arco_evidence_no_audience')}
      </p>
      {evidence.readiness_at && (
        <p>
          {copy('arco_evidence_readiness')}: {copy('arco_readiness_' + evidence.readiness_stage)} ·{' '}
          {new Date(evidence.readiness_at).toLocaleDateString()}
        </p>
      )}
      {evidence.audit_at && (
        <p>
          {copy('arco_evidence_audit')}: {new Date(evidence.audit_at).toLocaleDateString()}
        </p>
      )}
      {evidence.csv_period && (
        <p>
          {copy('growth_csv_snapshot')}: <bdi>{evidence.csv_period.join(' – ')}</bdi>
        </p>
      )}
    </div>
  )
}

export function ArcoSuggestions({ site, onCreated, onClose }) {
  const copy = useCopy()
  const query = useGetWorkflowRecommendationsQuery(site.id, { refetchOnMountOrArgChange: true })
  const [selected, setSelected] = useState(null)
  const [policy, setPolicy] = useState('review')
  const [activate, result] = useActivateWorkflowRecommendationMutation()
  const key = useRef(null)
  const submitting = useRef(false)
  const [error, setError] = useState('')
  async function confirm() {
    if (!selected || submitting.current) return
    submitting.current = true
    setError('')
    key.current ||= crypto.randomUUID()
    try {
      const row = await activate({
        site: site.id,
        recommendationId: selected.id,
        approvalPolicy: policy,
        key: key.current,
      }).unwrap()
      onCreated(row.id)
    } catch (issue) {
      setError(
        (issue?.code || issue?.data?.error?.code) === 'recommendation_changed'
          ? copy('arco_suggestion_changed')
          : issue?.message || copy('workflow_error'),
      )
    } finally {
      submitting.current = false
    }
  }
  function choose(item) {
    setSelected(item)
    setPolicy(item.configuration.approval_policy || 'review')
    key.current = null
    setError('')
  }
  function back() {
    setSelected(null)
    key.current = null
    setError('')
    query.refetch()
  }
  const plan = selected?.configuration
  return (
    <section className="card stack">
      <div className="split">
        <div className="agent-heading">
          <AgentAvatar agent="workflowAgent" size={68} />
          <div>
            <h2>{copy('arco_suggestions')}</h2>
            <p className="muted">{copy('arco_suggestions_help')}</p>
          </div>
        </div>
        <Button type="button" variant="secondary" onClick={onClose} disabled={result.isLoading}>
          {copy('cancel')}
        </Button>
      </div>
      {!selected ? (
        <>
          {query.isError && <p role="alert">{copy('workflow_connection_error')}</p>}
          {query.isFetching && <p role="status">{copy('strategy_loading')}</p>}
          {query.isError && (
            <Button variant="secondary" onClick={() => query.refetch()}>
              {copy('workflow_retry')}
            </Button>
          )}
          {query.currentData?.status === 'connection_required' && (
            <p>{copy('arco_suggestion_connection')}</p>
          )}
          {query.currentData?.status === 'active_workflow' && (
            <p>{copy('arco_suggestion_active')}</p>
          )}
          <div className="seo-choice-grid">
            {(query.currentData?.items || []).map((item) => (
              <article key={item.id} className="card stack">
                <h3>{item.configuration.name}</h3>
                <p>{copy('arco_reason_' + item.kind)}</p>
                <p className="muted">
                  {copy('workflow_every_' + item.configuration.interval_days)}
                </p>
                <Evidence evidence={item.evidence} />
                <Button
                  type="button"
                  variant="secondary"
                  disabled={query.isFetching || query.isError}
                  onClick={() => choose(item)}
                >
                  {copy('arco_suggestion_review')}
                </Button>
              </article>
            ))}
          </div>
        </>
      ) : (
        <>
          <h3>{copy('arco_review_question')}</h3>
          <p>{copy('arco_reason_' + selected.kind)}</p>
          <WizardReview
            entries={[
              [copy('website_name'), site.name || site.url],
              [copy('workflow_name'), plan.name],
              [copy('strategy_goal'), plan.goal],
              [copy('strategy_audience'), plan.audience],
              [copy('workflow_schedule'), copy('workflow_every_' + plan.interval_days)],
              [copy('strategy_count'), plan.item_count],
              [
                copy('workflow_policy_question'),
                copy(
                  plan.diagnostic_only ? 'arco_diagnostic_read_only' : 'workflow_policy_' + policy,
                ),
              ],
            ]}
          />
          {plan.diagnostic_only ? (
            <ol className="arco-plan-list">
              <li>
                <AgentAvatar agent="strategyAgent" size={48} />
                {copy('arco_diagnostic_readiness')}
              </li>
              <li>
                <AgentAvatar agent="seoAgent" size={48} />
                {copy('arco_diagnostic_seo')}
              </li>
              <li>
                <AgentAvatar agent="growthAgent" size={48} />
                {copy('arco_diagnostic_optional_growth')}
              </li>
            </ol>
          ) : (
            <>
              <ol className="arco-plan-list">
                {plan.run_audit && (
                  <li>
                    <AgentAvatar agent="seoAgent" size={48} />
                    {copy('arco_step_seo')}
                  </li>
                )}
                {plan.run_growth && (
                  <li>
                    <AgentAvatar agent="growthAgent" size={48} />
                    {copy('arco_step_growth')}
                  </li>
                )}
                <li>
                  <AgentAvatar agent="strategyAgent" size={48} />
                  {copy('arco_step_strategy')}
                </li>
                <li>
                  <AgentAvatar agent="assistant" size={48} />
                  {copy(policy === 'drafts' ? 'arco_step_content_auto' : 'arco_step_content')}
                </li>
              </ol>
              <label>
                {copy('workflow_policy_question')}
                <select
                  value={policy}
                  disabled={result.isLoading}
                  onChange={(e) => {
                    setPolicy(e.target.value)
                    key.current = null
                  }}
                >
                  <option value="review">{copy('workflow_policy_review')}</option>
                  <option value="drafts">{copy('workflow_policy_drafts')}</option>
                </select>
              </label>
              <p>
                {copy(policy === 'drafts' ? 'workflow_policy_drafts_help' : 'workflow_review_help')}
              </p>
            </>
          )}
          {plan.diagnostic_only && <p>{copy('arco_diagnostic_confirm_help')}</p>}
          {error && <p role="alert">{error}</p>}
          <div className="split">
            <Button type="button" variant="secondary" disabled={result.isLoading} onClick={back}>
              {copy('arco_suggestion_back')}
            </Button>
            <Button type="button" disabled={result.isLoading} onClick={confirm}>
              {copy('arco_confirm')}
            </Button>
          </div>
        </>
      )}
    </section>
  )
}
