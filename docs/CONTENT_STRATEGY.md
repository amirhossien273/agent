# Content strategist

The dedicated strategist generates proposed **new article drafts**, not WordPress changes.
It reuses the site's selected completed SEO audit and brand profile. It does not claim
competitor performance, search volume, rankings or live analytics without data.

## Data model

- `ContentStrategy`: workspace, website, generation task, source audit task, goal,
  audience, planning horizon, summary and source report identifiers.
- `ContentStrategyItem`: strategy, position, title, keyword, objective, rationale,
  brief, priority, evidence report identifiers, approved-by user and linked content task.
  Each proposal is independently approved and has at most one linked task.
- `Agent.kind = strategy`: only the `generate_content_strategy` tool can execute.
  The existing task queue handles generation, retries, status and cancellation.

## API and flow

- `POST /api/v1/strategies?website_id=...`: queue generation from a completed audit (editor).
- `GET /api/v1/strategies?website_id=...`: paginated plans.
- `GET /api/v1/strategies/{strategy_id}`: plan and proposals.
- `POST /api/v1/strategies/{strategy_id}/approve`: approve selected item IDs (manager).
  Approval atomically creates linked review-mode local-draft content tasks. Repeated
  requests return the existing task links.

All operations are workspace scoped; generation additionally checks the website matches
the audit data. Model outputs are typed and evidence references validated. The preview
does not automatically publish. The strategy is persisted separately from the worker result.

The initial operation uses at most 40 reports from one selected completed audit and up to
12 proposals per plan. It reports this coverage in the wizard and stores the exact source
IDs. Larger audits are not claimed to be fully analyzed by this planning operation.

Upgrade the database to revision `0005_content_strategy` using
`python -m alembic upgrade head` in the backend environment, then restart API/worker
and frontend. The dashboard entry is **استراتژیست محتوا / Content Strategist**.
