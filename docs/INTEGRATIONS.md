# Integration Registry and Operating Contract

Last checked: 2026-12-25. Status labels describe what was actually verified, not intended capability.

## Canonical integrations

| Integration | Role | Verified state | Limits / next verification |
|---|---|---|---|
| GitHub | Canonical source for code, issues, PRs, tests, migrations, experiment artifacts | App installation exists for Skepticxyz; repository selection is all; repository API reports Admin and Push. | Open draft PRs #6–#11 cover deterministic tool-use evaluation, hardware-aware training/safety evaluation, offline audio diagnostics, equipment/signal-flow validation, temporal feedback screening, and production-knowledge governance with synthetic cross-department evaluations. Review and merge only with explicit approval. Never store secrets or production-derived source data in GitHub. |
| Supabase | Project registry, connector registry, model/dataset/run metadata | Project ywwvuawlqjmugbxvmnkz is ACTIVE_HEALTHY; PostgreSQL 17; initial migration 20261225014409 is recorded. | RLS is enabled on the public tables. Runtime app connectivity is not yet implemented: the current FastAPI app still uses local SQLite for sessions. Least-privilege authenticated access needs explicit tests before any client exposure. |
| Vercel | Preview and deployment hosting | Project theatre-audio-ai-sandbox is linked to this GitHub repository. Preview root, /docs, /openapi.json and /api/dataset/summary previously returned HTTP 200. | App still has no verified Supabase query path. Seven credential-bearing variables were previously flagged with a `readable-secret` security issue despite encrypted storage. Do not consume them until credential scope and Sensitive-type storage are reviewed. No Production variables were previously returned. |
| Server4Agent | Optional remote workspace, shell runner, private app/API hosting, and background worker execution | Connector is available; account inspection returned Free plan, $2 hard cap, $0 spend, and no provisioned server/project. Official Free tier lists $0/month, one small server, 5 GB storage, one live public project, and $2 trial credits ([pricing](https://www.server4agent.com/pricing)). | Not provisioned. Free tier hard-stops at its limit; server compute and agent tasks consume metered credits. Potential future role: private, sanitized metadata processing and reproducible offline evaluation. Keep projects private; do not upload raw production media, performer recordings, credentials, or rights-unverified data. No live console, QLab, lighting-network, or cue-transport connections. Explicit budget approval required before provisioning or billable work. |
| Figma | UX, design system, responsive operator interfaces | File https://www.figma.com/design/POhmR4Wpikh4rWRD1N143S exists. | Product design artifacts live in Figma; implementation lives in GitHub. |
| Undermind | Deep research, scientific papers, citation-linked project context | Research workspace exists with a research sweep and cite-keyed synthesis. | Verify exact checkpoint and dataset licenses before adopting any model or corpus. |
| Firecrawl | External technical documentation, source discovery, and research | Standard research/scraping connector is available. | Alexandria provider feature is not available for this account; do not claim provider-index access. |
| Coding Agent | Structured task plans and implementation checklists | Task planning service is available. | A plan is not evidence that repository work was performed. Supply exact repository, branch, files, tests, constraints, and acceptance criteria. |
| Data | Structured analytics and reporting | Account-level Data settings previously returned unavailable. | Do not claim access to benchmark dashboards until service availability is verified. |
| Daybreak Defense Factory | Defensive security scans and vulnerability management | Bootstrap previously returned access denied / workspace not eligible. | No repository scan should be claimed unless a successful scan result is available. |

## Data flow and authority

1. GitHub is authoritative for versioned source, migrations, experiment protocols, synthetic evaluation assets, test reports, and review history.
2. Supabase stores operational metadata and structured registry records. It is not a replacement for Git history.
3. A database schema change starts as a reviewed SQL migration in GitHub. Apply it to Supabase only after review; then compare the applied migration history and schema.
4. Vercel preview deployment is the integration test target. Do not infer runtime connectivity merely because environment variables exist.
5. Figma owns visual design artifacts; GitHub owns implementation.
6. Undermind and Firecrawl support research; neither is the source of truth for deployed application behavior.
7. Server4Agent is optional remote execution. Provisioning, billable agent runs, public hosting, and any use of restricted data require separate approval and budget/privacy review.

## Credential and security rules

- Never commit API keys, database passwords, service-role keys, access tokens, private recordings, or .env files.
- Browser clients may use only the appropriate publishable/anonymous key with Row Level Security. Service-role credentials must remain server-side.
- RLS being enabled with no policies means ordinary client roles have no table access until explicit least-privilege policies are designed and reviewed.
- Keep credentials in the provider's secret/environment-variable manager. Do not copy secret values into issues, logs, docs, prompts, or benchmark artifacts.

## GitHub change workflow

1. Read the current repository tree, relevant files, open issues, and branch state.
2. Create a named feature branch from the current default branch.
3. Give Coding Agent a task brief that names the repository, branch, relevant files, existing tests, constraints, and acceptance criteria.
4. Implement a small, reviewable change on that branch.
5. Run the repository's actual documented tests and report exact results; do not substitute guessed commands.
6. Open a PR with summary, test evidence, migration impact, safety impact, and follow-up items.
7. Merge only after explicit approval.
