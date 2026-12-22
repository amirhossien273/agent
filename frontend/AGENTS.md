# Frontend conventions

- Use JavaScript, Next.js App Router, and npm. Keep route files small and put page compositions in `src/views`.
- Mount one Redux store per AppProviders instance. Keep server resources in RTK Query and client selections and preferences in slices.
- Put backend requests and SSE transport in `src/api`. Inject endpoint groups into the shared API.
- Keep refresh cookies managed by FastAPI and keep access tokens in memory. Reset workspace data and selections on logout or workspace switch.
- Use React Hook Form and Zod for forms. Add user-facing copy to the English and Persian next-intl messages.
- Run `npm run lint`, `npm run test`, and `npm run build` before shipping changes.

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during `next dev` or `next build` are part of the `experimental.agentUpgrade` workflow. Follow these reminders' instructions while respecting user instructions declining upgrades.

<!-- END:nextjs-agent-upgrade -->
