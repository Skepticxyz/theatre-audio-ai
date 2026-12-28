"""Draft preview-only Supabase registry reader. No writes, no arbitrary SQL."""
from __future__ import annotations

import logging
import os
import re
from collections.abc import Mapping
from typing import Callable, Any

ROLE = "theatre_registry_reader"
PROJECT_SLUG = "theatre-audio-ai"
MAX_ROWS = 50
LOG = logging.getLogger(__name__)

# Exact table/column allowlist. No browser-controlled SQL identifiers.
_QUERIES = {
    "projects": "SELECT slug, left(name, 160), status FROM public.projects WHERE slug = %s ORDER BY slug LIMIT %s",
    "workstreams": "SELECT slug, left(name, 160), status FROM public.workstreams WHERE project_id IN (SELECT id FROM public.projects WHERE slug = %s) ORDER BY slug LIMIT %s",
    "connector_registry": "SELECT left(connector_key, 160), status FROM public.connector_registry WHERE project_id IN (SELECT id FROM public.projects WHERE slug = %s) ORDER BY connector_key LIMIT %s",
    "model_registry": "SELECT left(model_key, 160), left(name, 160), status FROM public.model_registry WHERE project_id IN (SELECT id FROM public.projects WHERE slug = %s) ORDER BY model_key LIMIT %s",
    "datasets": "SELECT left(name, 160), left(version, 80), left(verification_status, 80) FROM public.datasets WHERE project_id IN (SELECT id FROM public.projects WHERE slug = %s) ORDER BY id LIMIT %s",
    "training_runs": "SELECT id::text, status, created_at::text FROM public.training_runs WHERE project_id IN (SELECT id FROM public.projects WHERE slug = %s) ORDER BY id LIMIT %s",
    "evaluation_runs": "SELECT id::text, left(task, 160), evaluated_at::text FROM public.evaluation_runs WHERE project_id IN (SELECT id FROM public.projects WHERE slug = %s) ORDER BY id LIMIT %s",
    "research_references": "SELECT left(title, 160), verified_at::text FROM public.research_references WHERE project_id IN (SELECT id FROM public.projects WHERE slug = %s) ORDER BY id LIMIT %s",
}


class RegistryUnavailable(RuntimeError):
    """Always sanitized; never includes an upstream exception or credentials."""


def _settings(env: Mapping[str, str]) -> dict[str, Any]:
    if env.get("THEATRE_REGISTRY_ENABLED") != "1" or env.get("VERCEL_ENV") != "preview":
        raise RegistryUnavailable("Registry disabled")
    host = env.get("THEATRE_REGISTRY_HOST", "")
    ref = env.get("THEATRE_REGISTRY_PROJECT_REF", "")
    password = env.get("THEATRE_REGISTRY_PASSWORD", "")
    cert = env.get("THEATRE_REGISTRY_CA_FILE", "")
    if not re.fullmatch(r"[a-z0-9]{20}", ref) or not password or not cert:
        raise RegistryUnavailable("Registry unavailable")
    if host == f"db.{ref}.supabase.co":
        user = ROLE
    elif re.fullmatch(r"[a-z0-9-]+\.pooler\.supabase\.com", host):
        user = f"{ROLE}.{ref}"
    else:
        raise RegistryUnavailable("Registry unavailable")
    return dict(host=host, port=5432, dbname="postgres", user=user,
                password=password, sslmode="verify-full", sslrootcert=cert,
                connect_timeout=4, application_name="theatre-registry-preview",
                prepare_threshold=None)


def _connect(**settings):
    # Optional dependency; core local app does not import or install the driver.
    import psycopg
    return psycopg.connect(**settings)


class RegistryReader:
    def __init__(self, env: Mapping[str, str] | None = None, connect: Callable = _connect):
        self._env = os.environ if env is None else env
        self._connect = connect

    def _read(self, query: str, limit: int) -> list[tuple]:
        if type(limit) is not int or not 1 <= limit <= MAX_ROWS:
            raise RegistryUnavailable("Registry unavailable")
        settings = _settings(self._env)
        try:
            with self._connect(**settings) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SET TRANSACTION READ ONLY")
                    cursor.execute("SET LOCAL statement_timeout = '2000ms'")
                    cursor.execute("SET LOCAL lock_timeout = '500ms'")
                    cursor.execute("SELECT current_user, session_user")
                    if cursor.fetchone() != (ROLE, ROLE):
                        raise RegistryUnavailable("Registry unavailable")
                    cursor.execute(query, (PROJECT_SLUG, limit))
                    rows = cursor.fetchmany(limit + 1)
                    if len(rows) > limit:
                        raise RegistryUnavailable("Registry unavailable")
                    return rows
        except Exception:
            LOG.warning("Registry read failed")
            raise RegistryUnavailable("Registry unavailable") from None

    def projects(self, limit=MAX_ROWS): return self._read(_QUERIES["projects"], limit)
    def workstreams(self, limit=MAX_ROWS): return self._read(_QUERIES["workstreams"], limit)
    def connectors(self, limit=MAX_ROWS): return self._read(_QUERIES["connector_registry"], limit)
    def models(self, limit=MAX_ROWS): return self._read(_QUERIES["model_registry"], limit)
    def datasets(self, limit=MAX_ROWS): return self._read(_QUERIES["datasets"], limit)
    def training_runs(self, limit=MAX_ROWS): return self._read(_QUERIES["training_runs"], limit)
    def evaluation_runs(self, limit=MAX_ROWS): return self._read(_QUERIES["evaluation_runs"], limit)
    def research(self, limit=MAX_ROWS): return self._read(_QUERIES["research_references"], limit)

    def health(self) -> bool:
        # Authenticated server-side callers see status only, never row contents.
        return bool(self.projects(limit=1))
