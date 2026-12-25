# Security policy

## Supported deployment posture

The Docker Compose configuration is intended for local development. It binds the published application port to loopback (127.0.0.1) so it is not exposed to the LAN or internet by default.

The API does not currently implement user authentication or per-session authorization. Do not publish it directly to an untrusted network. Before any shared or public deployment, put it behind an authenticated reverse proxy or gateway, enforce per-user/session authorization, and configure request, upload, and rate limits at that boundary.

## Reporting a vulnerability

Do not include credentials, private production recordings, performer data, or other sensitive production material in a public issue. Contact the repository maintainer privately with a concise reproduction and impact description.

## Secrets and dependencies

Keep credentials in local environment files that are not committed. The .env.example pattern is the only environment-file pattern intentionally allowed in Git. CI audits runtime, development, and training dependency sets and scans tracked files for likely secrets.

## Local API authentication setup

The API fails closed when `THEATRE_AUDIO_API_TOKEN` is not configured or is shorter than 32 characters. Copy `.env.example` to `.env`, replace the placeholder with a long random secret (for example, generate one with `python -c 'import secrets; print(secrets.token_urlsafe(48))'`), and keep `.env` out of version control. Docker Compose passes this value into the application. The browser client prompts for the API token and keeps it in the current tab's session storage. Each created session receives a separate random access token; only its SHA-256 hash is stored in SQLite. Session reads, chat and exports require both the API bearer token and that session token. Existing sessions created before this migration have no session token and must be recreated.
