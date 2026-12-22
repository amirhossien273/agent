# Architecture

The FastAPI backend follows Route → Controller → Service → Repository → Entity. The Next.js App Router serves the dashboard. RTK Query owns cached API resources, and authenticated server-sent events update task and step caches. Each AppProviders instance owns its Redux store, while FastAPI owns the refresh cookie.

- `app/routes/v1` declares paths, HTTP methods, request and response schemas, and dependencies. `app/routes/api.py` registers the versioned routers.
- `app/controllers` delegates to request-scoped services and handles HTTP details such as session cookies, file downloads, and event stream formatting. `app/exceptions/http.py` maps errors to the existing JSON error envelope.
- `app/services` applies business rules, checks workspace access, manages transactions, and coordinates external integrations, the agent, and background operations. The request unit of work commits or rolls back the shared session.
- `app/repositories` contains SQLAlchemy queries, workspace-scoped reads, pagination, and dialect-specific locks and upserts. Repositories share the caller's session.
- `app/entities` defines one mapped entity per file and registers them with a single SQLAlchemy metadata object. Alembic imports that metadata. The refactor retains the existing table names, columns, foreign keys, indexes, constraints, and revision history.
- `app/schemas` defines Pydantic requests, filters, and public response fields. Auth, website, and provider responses expose only public fields.
- `app/dependencies` composes controllers, services, repositories, and a database session per request using FastAPI dependency injection.

The worker uses a standalone process. Both databases persist the queue, per-step outcomes, and write intent. Local SQLite uses WAL and reserves its write transaction before examining claimable tasks. PostgreSQL uses `SELECT FOR UPDATE SKIP LOCKED` for concurrent claims. [SQLite transaction control](https://sqlite.org/lang_transaction.html)

The agent takes per-site configuration and validated instructions. Model output proposes actions. The tool registry validates inputs and separates read operations, draft writes, and approval-only actions. The WordPress adapter uses fixed routes and connects to checked public IP addresses while preserving the original TLS hostname. Redirects require the user to correct the configured site URL. Site and provider credentials are encrypted with an independently configured application key.

Review-mode drafts are generated locally before a remote write. Approval records the reviewed content revision. The worker rechecks that revision and compares the saved WordPress modification timestamp when updating or publishing an already linked item. Local edits may require a new synchronization before publication. External writes run after the write intent is committed. A worker that cannot verify a remote outcome leaves the task for manual review.

The ArvanCloud AIaaS adapter targets the configured HTTPS chat-completions endpoint. It uses native function calling when enabled and validated JSON planning otherwise. The WordPress adapter follows the [REST API reference](https://developer.wordpress.org/rest-api/reference/) and [application password handbook](https://developer.wordpress.org/advanced-administration/security/application-passwords/).
