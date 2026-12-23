# Content strategist

The dedicated strategist starts with a business goal and an automatic, read-only WordPress
readiness assessment. The SEO audit is optional: if the user does not choose one,
the latest completed audit for this website is used if it has reports. No report is
required for launching a new website. Search volume, traffic and competitor facts
are never assumed without data.

## Data model

- `SiteReadinessReport`: independent, persistent inventory and assessment, linked to
  the website, strategy and generation task. Distinguishes foundational gaps,
  growth readiness and uncertainty; does not infer a website's age.
- `ContentStrategy`: workspace, website, generation task, optional source audit task,
  goal, audience, planning horizon, summary and source report identifiers.
- `ContentStrategyItem`: strategy, position, title, keyword, objective, rationale,
  brief, priority, evidence report identifiers, content type, optional existing
  WordPress target, approved-by user and linked content task.
- `Agent.kind = strategy`: only the `generate_content_strategy` tool can execute.
  The existing task queue handles generation, retries, status and cancellation.

## API and flow

- `POST /api/v1/strategies?website_id=...`: queue generation (editor).
- `GET /api/v1/strategies?website_id=...`: paginated plans.
- `GET /api/v1/strategies/{strategy_id}`: plan, readiness and proposals.
- `POST /api/v1/strategies/{strategy_id}/approve`: approve selected item IDs (manager).
  Approval atomically creates linked review-mode content tasks: local article drafts,
  page drafts, or an edit preview of a verified existing target. Repeated requests
  return existing task links. Existing WordPress write approval still applies.

The worker inventories up to 100 pages and 20 posts (including unpublished drafts),
samples body content from up to 14 pages and 3 posts, and evaluates the business
foundation before generating proposals. If inventory is incomplete, absence is not
reported as certain. The exact inventory metadata and assessment are saved, but
body samples are not persisted to the readiness record. The model's reported
existing-page IDs and optional SEO evidence IDs are checked against input.
For larger sites this is explicitly a sample, not an exhaustive audit. Up to 40 SEO
reports and 12 plan items are used per run.

Upgrade the database to revision `0006_strategy_readiness` using
`python -m alembic upgrade head` in the backend environment, then restart API/worker
and frontend. Existing strategies remain readable; older plans have no readiness record.
The dashboard entry is **استراتژیست محتوا / Content Strategist**.
