# WordPress AI Agent

- Use Python 3.12+, async SQLAlchemy with SQLite for local development and PostgreSQL for production, and Next.js App Router with Redux Toolkit and RTK Query.
- Follow Route → Controller → Service → Repository → Entity. Keep URL declarations and dependency wiring in routes, HTTP responses in controllers, business rules and transaction boundaries in services, and SQL in repositories.
- Define each SQLAlchemy entity in its own file under `app/entities` and register it in the package initializer. Put Pydantic inputs and public responses in `app/schemas`.
- Compose request-scoped services and controllers in `app/dependencies`. Keep external protocols in integration packages.
- Scope all resource queries to a workspace. Keep secrets in server-side credential storage and out of logs, prompts, and API responses.
- Keep WordPress tool arguments explicit and validated. Require approval for publication, scheduling, and trash. Record write attempts before external requests. Resume from persisted step results and stop for manual reconciliation when the outcome is uncertain.
- Change database schemas through Alembic. Keep migrations compatible with SQLite and PostgreSQL. Serialize queue claims with SQLite write transactions and use PostgreSQL row locks in production.
- Run pytest and Ruff in backend, and run npm lint, test, and build scripts in frontend. See `frontend/AGENTS.md` for frontend conventions.
