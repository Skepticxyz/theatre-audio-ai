# Integration Registry and Operating Contract

Last checked: 2026-12-25. Status labels describe what was actually verified, not intended capability.

## Canonical integrations

| Integration | Role | Verified state | Limits / next verification |
|---|---|---|---|
| GitHub | Canonical source for code, issues, PRs, tests, migrations, experiment artifacts | App installation exists for Skepticxyz; repository selection is all; repository API reports Admin and Push. Feature branch creation, file writes, issue creation, and PR creation all succeeded. | PR #2, #3 and #4 are open and unmerged. PR #3's latest benchmark-label validation change passed both push CI run 51717026199 and pull-request CI run 51717031261. PR #4 is the docs/schema baseline and should be reviewed before PR #3 is rebased/updated. Merge remains pending explicit approval. Never store secrets in GitHub. |
| Supabase | Project registry, connector registry, model/dataset/run metadata | Project ywwvuawlqjmugbxvmnkz is ACTIVE_HEALTHY; PostgreSQL 17; 12 public tables; RLS enabled on all 12. Initial migration version 20261225014409 is recorded. | No public RLS policies were found. Runtime app connectivity is not yet implemented: the current FastAPI app still uses local SQLite for sessions. Least-privilege authenticated access needs explicit tests before any client exposure. |
| Vercel | Preview and deployment hosting | Project theatre-audio-ai-sandbox is linked to this GitHub repository. Supabase Marketplace integration provisioned environment variables for Development and Preview. | Preview root, /docs, /openapi.json and /api/dataset/summary were fetched successfully; the latter returned 5,000 rows. No Supabase query path exists in the current app, so runtime DB connectivity remains unverified. Vercel currently has Supabase integration variables in Development and Preview only; no Production variables were returned. Seven credential-bearing variables are flagged by Vercel with the `readable-secret` security issue despite being stored as encrypted variables. Do not consume them in application code until credential scope and Sensitive-type storage are reviewed. No values were decrypted or displayed. |
| Figma | UX, design system, responsive operator interfaces | File https://www.figma.com/design/POhmR4Wpikh4rWRD1N143S exists. Account is an admin on the Starter team. | File canvas is currently blank; no screens or component library have been authored yet. |
| Undermind | Deep research, scientific papers, citation-linked project context | Project workspace exists and includes a research sweep with 111 references. Project context note is maintained there. | Verify exact checkpoint and dataset licenses before adopting any model or corpus. |
| Firecrawl | External technical documentation, source discovery, and research | Standard research/scraping connector is available. | Alexandria status endpoint explicitly reports the feature is not available for this account. |
| Coding Agent | Structured task plans and implementation checklists | Task planning service is available. | Tool receives a task brief only; it does not fetch the repository, edit files, or persist context. Always supply actual repository, branch, files, tests, and acceptance criteria. |
| Data | Structured analytics and reporting | Data settings read returned unavailable. | Do not claim access to benchmark dashboards until service becomes available. |
| Daybreak Defense Factory | Defensive security scans and remediation | Bootstrap returned access denied / workspace not eligible. | No repository scan has been run. Retry only after workspace access is enabled. |

## Data flow and authority

1. GitHub is authoritative for versioned source, migration files, experiment protocol, result manifests, test reports, and review history.
2. Supabase stores operational metadata and structured registry records. It is not a replacement for Git history.
3. A database schema change starts as a reviewed SQL migration in GitHub. Apply it to Supabase only after review; then compare the applied migration history and schema.
4. Vercel preview deployment is the integration test target. Do not infer runtime connectivity merely because environment variables exist.
5. Figma owns visual design artifacts; GitHub owns implementation.
6. Undermind and Firecrawl support research; neither is the source of truth for deployed application behavior.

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

## Current GitHub access repair outcome

The previous HTTP 403 is no longer reproducing. The GitHub App installation is visible for Skepticxyz, repository selection is all, and repository metadata returns Admin and Push permissions. Branch creation, file writes, issue creation, and PR creation all succeeded through the connector. PR #4 remains open and has not been merged.
