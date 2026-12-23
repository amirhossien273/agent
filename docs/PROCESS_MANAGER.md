# Process Manager

The Process Manager coordinates **repeated or multi-step work** across the existing
SEO Analyst, Content Strategist and Content Assistant. It is an independent
`Agent.kind = workflow` profile, backed by an explicit deterministic orchestration
service; it does not call an LLM simply to decide the order of known dependencies,
and cannot run arbitrary or WordPress-writing tools itself.

## Persistence and security

- `Workflow`: website, workspace, manager agent, requester, goal and configuration,
  cadence (once, daily, weekly, every 30 days), next execution time and active flag.
- `WorkflowRun`: scheduled occurrence, state, audit and strategy task IDs, strategy
  ID, accepted content task IDs and errors.
- Existing `Task`, `TaskStep`, `ToolExecution`, strategy and approval entities
  remain the sources of truth. No separate execution queue is introduced.
- Worker ticks claim due rows under database locks and enqueue dependency tasks
  transactionally. A recurrence does not overlap an unfinished run. A delayed
  recurrence runs once when eligible, rather than backfilling all missed periods.
- The scheduler rechecks the creator's current workspace manager role and
  site/agent status. A disabled or inaccessible workflow fails safely.
- Managers review and select strategy proposals or finish without drafting.
  Content tasks use review mode, and WordPress writes still require their own
  approval. Pausing stops new scheduled runs, not tasks already underway.

## Flow

Optional audit of published pages **or** posts → strategy generation → proposal
review → approved content tasks → final status. Each step links to the existing
task details. If an audit or strategy fails, the run records the failure without
silently continuing. Workflows without a new audit can use the strategist's
automatic readiness assessment and latest available report.

## API

- POST /api/v1/workflows?website_id=...
- GET /api/v1/workflows?website_id=...
- PATCH /api/v1/workflows/{id} (pause/resume)
- GET /api/v1/workflows/{id}/runs (paginated history)
- POST /api/v1/workflows/{id}/runs/{run_id}/approve (selected proposal IDs; empty finishes without new drafts)

Upgrade to Alembic revision `0007_workflows`, restart API and worker, then restart
frontend. The worker must be running for automatic schedules to progress.

## Continuous management (Arco)

New and existing recurring workflows can use one of two explicit approval
policies. Existing definitions without the field keep manual review.

- `review`: approve strategy proposals before content production, as before.
- `drafts`: automatically prepare **local-only** drafts for new articles and
  pages after the strategy completes. Existing WordPress revision proposals
  remain unassigned for human review; no automatic WordPress write or publish
  step is queued. The run can finish and the next cycle can proceed. Permission
  is checked again by the worker. Change the policy only between active runs.

Each subsequent run passes the immediately preceding persisted strategy and
its proposal/task outcomes to the strategist. Existing local titles and exact
previously assigned new-content titles are suppressed, without claiming semantic
deduplication or fresh analytics on an old upload. A unified run report is
derived from persisted tasks, plan, and growth report: pages checked, proposals,
assigned work, completed drafts, errors, remaining proposals and next action.
The dashboard shows the latest run of the newest workflow for the active site;
the manager page retains paginated history. CSV periods are reported explicitly.
No new migration is needed for these additions; configuration and outcomes use
the existing workflow/task/strategy records.

## Arco recommendations

`GET /api/v1/workflows/recommendations?website_id=...` is a read-only,
deterministic recommendation over saved brand context, readiness assessments,
SEO history and the latest CSV import. Unknown readiness recommends assessment,
not an assertion that the site is empty. A growth recommendation uses a CSV
not yet represented by the latest growth report. The initial plan defaults to
manual review; the user may explicitly choose local automatic drafts in the
review screen.

`POST /api/v1/workflows/recommendations/activate?website_id=...` accepts a
reviewed recommendation ID and approval policy. It rechecks current evidence
under the workspace lock before creating the existing workflow definition,
supports idempotent retries, and rejects stale or overlapping recommendations.
While any workflow is active or has unfinished runs on the site, recommendations
are suppressed; a manager may still create a manual workflow deliberately.
No network call, task creation, or LLM usage occurs merely by viewing suggestions.
