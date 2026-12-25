# Security policy

## Supported deployment posture

The Docker Compose configuration is intended for local development. It binds the published application port to loopback (127.0.0.1) so it is not exposed to the LAN or internet by default.

The API does not currently implement user authentication or per-session authorization. Do not publish it directly to an untrusted network. Before any shared or public deployment, put it behind an authenticated reverse proxy or gateway, enforce per-user/session authorization, and configure request, upload, and rate limits at that boundary.

## Reporting a vulnerability

Do not include credentials, private production recordings, performer data, or other sensitive production material in a public issue. Contact the repository maintainer privately with a concise reproduction and impact description.

## Secrets and dependencies

Keep credentials in local environment files that are not committed. The .env.example pattern is the only environment-file pattern intentionally allowed in Git. CI audits runtime, development, and training dependency sets and scans tracked files for likely secrets.
