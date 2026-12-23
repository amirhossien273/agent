# WordPress AI Agent

WordPress AI Agent connects a workspace to one or more WordPress sites. Create and review content, ask the agent to execute a plan, and inspect the resulting WordPress drafts and activity. The API, queue worker, and frontend run independently. Use a local SQLite file for development and PostgreSQL in production. The application uses native processes and requires no Docker, Redis, or Celery.

## Requirements

- Python 3.12 or newer and Node.js 20.19 or newer with npm.
- PostgreSQL 15 or newer for production. Local development uses SQLite through the Python runtime.
- An HTTPS WordPress site and an application password for its WordPress account.
- An ArvanCloud AIaaS endpoint, API key, and the model identifier shown in the endpoint settings.

## Database setup

For local development, keep `DATABASE_URL=sqlite+aiosqlite:///./wordpress_agent.db` from `backend/.env.example`. The migration creates the file in `backend`. Start the API and worker from `backend` so both processes open the same local file. The sample config uses one worker slot.

For production, run these commands as a PostgreSQL administrator in `psql`.

```sql
CREATE ROLE wordpress_agent LOGIN;
\password wordpress_agent
CREATE DATABASE wordpress_agent OWNER wordpress_agent;
```

## Backend on Linux

```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
cp .env.example .env
```

## Backend on Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Set-Location backend
Copy-Item .env.example .env
```

For PostgreSQL, set `DATABASE_URL=postgresql+asyncpg://wordpress_agent:password@database-host:5432/wordpress_agent` and percent-encode special characters in the password. Set `APP_ENV=production` on the server. Generate independent secrets using the project Python interpreter and put the results in `JWT_SECRET` and `ENCRYPTION_KEY`.

```sh
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Use `../.venv/Scripts/python.exe` in place of `python` on Windows if the virtual environment is inactive. From `backend`, run the migration and start the API. Run the worker in a separate terminal with the same environment.

```sh
python -m alembic upgrade head
python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --reload
python -m app.workers.main
```

`GET /health` checks the API process. `GET /ready` also checks the database and recent worker heartbeat. Developer API documentation is available at `/docs`.

## Frontend

From `frontend`, run `npm ci` and `npm run dev`, then open `http://localhost:5173`. Next.js forwards `/api/v1` to FastAPI at `127.0.0.1:8000`, keeping the requests and refresh cookie on the frontend origin. Set `WORDPRESS_API_ORIGIN` in `frontend/.env.local` for a different local backend. The frontend settings and sample public values are in `frontend/.env.example`.

Run `npm run build` and `npm run start -- --hostname 127.0.0.1 --port 3000` for production. Configure FastAPI `CORS_ORIGINS` to include the origin used by the dashboard. See [Native deployment](docs/DEPLOYMENT.md).

## Verify with live integrations

1. From your ArvanCloud AIaaS endpoint settings, copy the HTTPS base URL into `ARVAN_BASE_URL` in `backend/.env`. Use the base URL for the chat-completions API, including any endpoint-specific path. Set `ARVAN_API_KEY` and `ARVAN_DEFAULT_MODEL` for the server default. Set `ARVAN_ALLOWED_BASE_URLS` to a JSON array if you manage additional endpoints with their own model keys.
2. In **Settings → ArvanCloud AI models**, add a model and test the connection. You can set a workspace default and enable native tool calling or JSON mode when your endpoint supports them. Otherwise the agent validates a JSON response requested through the prompt. Keys entered in Settings are encrypted.
3. Add the canonical HTTPS site URL and the WordPress account's application password in **Websites**. Run **Test connection** with a WordPress account that has permission to edit the requested pages and posts.
4. Select the website and an enabled ArvanCloud model in **AI Agent**. Ask it to create a page or post, or to edit an existing item by title. If multiple items match, choose the correct record. The app shows the proposed draft or revision beside the execution plan.
5. Approve with a workspace manager or admin account. The worker creates a draft or applies the reviewed revision to the existing item. Open the returned WordPress link or editor link. If the source changed after preview, request a fresh preview.
6. Edits preserve supported native HTML and Gutenberg sections. The agent reports detected page-builder content and keeps it available for editing in WordPress. SEO metadata stays local when the site lacks writable REST fields. Request a featured image when creating a page or post and set `ARVAN_IMAGE_MODEL=Gemini-3-Pro-Image-Preview` in `backend/.env`. The same ArvanCloud endpoint generates the image for the preview. After approval, the worker uploads it and sets it as the draft’s featured image. If you enforce a daily AI budget, set `ARVAN_IMAGE_USD_PER_IMAGE` to your per-image estimate.

## Tests

From `backend` run `python -m pytest` and `python -m ruff check`. The default integration suite uses a temporary SQLite file. Set `TEST_DATABASE_URL` to a disposable PostgreSQL database to run the same database tests there. The PostgreSQL tests create and remove their own isolated schema. Tests use mock WordPress and AI endpoints.

From `frontend` run `npm run lint`, `npm run test`, and `npm run build`.

## SEO audit agent

Open **SEO Agent** for the selected website. The backend automatically uses the workspace’s
enabled read-only SEO agent or provisions a default one on first audit; no selection is needed. A manager can disable or configure it in Agents. Run the existing
Alembic upgrade before using the feature. Existing agents remain content agents.

Choose one or more published WordPress pages or posts from the list, or audit all published items of the chosen type
(the worker follows WordPress pagination). Ten built-in checks cover technical and semantic SEO;
save up to ten unique expert criteria per website; they are automatically snapshotted for each run. Results distinguish passed, failed and unknown
checks, with evidence and recommendations. SEO metadata and target keywords that WordPress
does not expose are marked unknown rather than invented. Semantic checks use the configured
AI provider and consume its normal budget. Bulk runs inventory published IDs using pagination, then analyze batches of five. Each batch commits independently; the worker resumes from its saved cursor, with normal cancellation and retry handling. Removed or unpublished items are reported as unknown rather than silently skipped.

Results are stored in independent, workspace-scoped seo_audit_reports records (one per WordPress item per audit), linked to the Website and Task. Reopen or compare them from SEO history.
A workspace manager selects failed checks for a page and a separate, enabled content agent.
The server creates a review-mode remediation task tied to the source audit, with an explicit
WordPress record ID. It prepares a revision but cannot write to WordPress until the manager
approves the existing preview workflow. Unsupported changes (such as a URL migration or
page-builder-specific edits) may require manual work; the content editor's revision safeguards
are unchanged. Re-run the audit after applying changes to compare the criteria.
