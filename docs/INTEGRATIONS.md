# Integration Registry and Operating Contract

Last checked: 2026-12-26. Status labels describe what was actually verified, not intended capability.

## Canonical integrations

| Integration | Role | Verified state | Limits / next verification |
|---|---|---|---|
| GitHub | Canonical source for code, issues, PRs, tests, migrations, experiment artifacts | The GitHub App installation is connected. Branch creation, file reads/writes, PR creation, and CI inspection succeeded. PRs #6–#11, #13, #14, and #17 are merged; the original open-PR queue is empty. The current follow-up work is isolated on `feature/qwen3-native-sft-pipeline` pending review. | Open PRs before the current follow-up branch: none. The latest reviewed `main` commit was `6140bbd01377208d2ae58eda1be1cdc47bcf44ed`; its `tests` and `security-regression` workflows passed. New commits require fresh checks. Never store secrets in GitHub. |
| Supabase | Project registry, connector registry, model/dataset/run metadata | Project ywwvuawlqjmugbxvmnkz is ACTIVE_HEALTHY on PostgreSQL 17. The public schema contains 12 tables and all 12 have RLS enabled. Migration 20261225014409 is applied. Current security, performance, and health checks completed with no warning-or-higher findings returned. | The FastAPI app still uses local SQLite for sessions and has no Supabase query path. RLS being enabled does not by itself grant access; no public policies were found in the prior policy review. Keep the app/database boundary disabled until a least-privilege server-side design and tests are completed. |
| Vercel | Preview and deployment hosting | Project theatre-audio-ai-sandbox is linked to this GitHub repository. A branch deployment for `docs/plain-language-project-guide` at commit `49430998` reached READY. Later commits queued additional branch deployments when last checked. Firecrawl also retrieved the project's public homepage with HTTP 200 and confirmed that the browser prototype and 5,000-row synthetic dataset summary were visible. | Project metadata reports `live=false`; the READY branch preview is not proof of production readiness. Supabase runtime connectivity remains absent. A prior environment review recorded seven credential-bearing variables flagged `readable-secret`; the current Security Review lookup returned 404, so that finding's present status could not be revalidated. No secret values were read or displayed. |
| Server4Agent | Optional remote workspace, shell runner, private app/API hosting, and background worker execution | As last checked on 2026-12-25, the connector was available; account inspection showed the Free plan, a $2 hard cap, $0 spend, and no provisioned server/project. The published Free tier listed $0/month, one small server, 5 GB storage, one live public project, and $2 trial credits ([pricing](https://www.server4agent.com/pricing)). | Not provisioned. Server compute and agent tasks may consume metered credits; the $0 project budget remains the constraint. Potential future role: private, sanitized metadata processing and reproducible offline evaluation. Do not upload raw production media, performer recordings, credentials, or rights-unverified data. No live console, QLab, lighting-network, or cue-transport connections. |
| Figma | UX, design system, desktop operator interfaces | File https://www.figma.com/design/POhmR4Wpikh4rWRD1N143S exists (last checked 2026-12-25). | The last recorded inspection found a blank canvas with no screens or component library. Recheck before treating that as current. |
| Undermind | Deep research, scientific papers, citation-linked project context | Workspace “Theatre Audio AI” exists. Two completed searches are present: “Live sound diagnostics and equipment-aware audio engineering” (262 relevant references) and “Theatre Audio AI model and dataset research” (111 relevant references). The workspace contains three files. | Search reference counts may overlap and are not a deduplicated total. Verify exact checkpoint and dataset licenses before adopting any model or corpus. |
| Firecrawl | External technical documentation, source discovery, and research | Standard scraping worked in this review: the GitHub documentation branch and deployed preview homepage were both retrieved successfully. | The Alexandria status endpoint still reports that Alexandria is not available for this account. Scraped pages are evidence for the fetched version only, not a source of truth for deployed application behavior. |
| Coding Agent | Structured task plans and implementation checklists | Task planning service is available. | Tool receives a task brief only; it does not fetch the repository, edit files, run tests, or persist project state. Always supply the actual repository, branch, files, tests, and acceptance criteria. |
| Data | Structured analytics and reporting | A prior Data settings read returned unavailable. | Do not claim access to benchmark dashboards until the service is confirmed available. |
| Daybreak Defense Factory | Defensive security scans and remediation | A previous bootstrap returned access denied / workspace not eligible. | No repository scan has been run. Do not describe the repository as security-scanned by Daybreak. Retry only after workspace access is enabled. |

## Data flow and authority

1. GitHub is authoritative for versioned source, migration files, experiment protocol, result manifests, test reports, and review history.
2. Supabase stores operational metadata and structured registry records. It is not a replacement for Git history.
3. A database schema change starts as a reviewed SQL migration in GitHub. Apply it to Supabase only after review; then compare the applied migration history and schema.
4. Vercel branch previews are useful integration-test targets. A successful deployment does not prove that Supabase runtime connectivity or production readiness exists.
5. Figma owns visual design artifacts; GitHub owns implementation.
6. Undermind and Firecrawl support research; neither is the source of truth for deployed application behavior.

## Credential and security rules

- Never commit API keys, database passwords, service-role keys, access tokens, private recordings, or `.env` files.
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
7. Follow the repository's normal review and merge process.

## Current GitHub access status

The previous HTTP 403 is no longer reproducing. The original pull-request backlog has been merged and the open-PR API returned an empty list before this follow-up branch was created. The current Qwen3 pipeline work is proposed through a separate reviewable branch; do not merge it without normal review and passing checks.
