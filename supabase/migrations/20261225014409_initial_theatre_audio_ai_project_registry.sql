-- Baseline migration reconstructed from the applied Supabase migration history
-- and live public-schema introspection on 2026-12-24.
-- Existing project already records migration version 20261225014409.
-- Do not reapply this baseline to that existing database; use it for fresh
-- environments and reconcile with the Supabase migration list command.

create table public.projects (
  id uuid primary key default gen_random_uuid(),
  slug text not null unique,
  name text not null,
  description text,
  status text not null default 'active' check (status in ('active','paused','archived')),
  goals jsonb not null default '[]'::jsonb,
  constraints jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create table public.workstreams (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  slug text not null,
  name text not null,
  status text not null default 'planned' check (status in ('planned','active','blocked','complete','archived')),
  owner text, notes text, metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
  unique (project_id, slug)
);
create table public.connector_registry (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  connector_key text not null, purpose text not null,
  status text not null default 'planned' check (status in ('connected','partial','planned','blocked')),
  canonical_location text, last_verified_at timestamptz, notes text,
  metadata jsonb not null default '{}'::jsonb,
  unique (project_id, connector_key)
);
create table public.equipment (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  manufacturer text, model text not null, category text,
  specifications jsonb not null default '{}'::jsonb,
  source_urls jsonb not null default '[]'::jsonb,
  verification_status text not null default 'unverified',
  notes text, created_at timestamptz not null default now()
);
create table public.datasets (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  name text not null, version text, source_url text, license text, provenance text,
  intended_tasks jsonb not null default '[]'::jsonb,
  verification_status text not null default 'unverified',
  metadata jsonb not null default '{}'::jsonb, created_at timestamptz not null default now()
);
create table public.dataset_assets (
  id uuid primary key default gen_random_uuid(),
  dataset_id uuid not null references public.datasets(id) on delete cascade,
  asset_reference text, label_data jsonb not null default '{}'::jsonb,
  split text check (split in ('train','validation','test','unassigned')),
  rights_status text not null default 'unverified',
  metadata jsonb not null default '{}'::jsonb, created_at timestamptz not null default now()
);
create table public.model_registry (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  model_key text not null, name text not null, family text, provider text,
  model_type text not null default 'open_weight'
    check (model_type in ('open_weight','frontier_api','embedding','audio_encoder','other')),
  intended_role text, license text, source_url text,
  status text not null default 'candidate'
    check (status in ('candidate','benchmarking','approved','deprecated')),
  metadata jsonb not null default '{}'::jsonb,
  unique (project_id, model_key)
);
create table public.model_versions (
  id uuid primary key default gen_random_uuid(),
  model_id uuid not null references public.model_registry(id) on delete cascade,
  version_label text not null, checkpoint_reference text, quantization text,
  runtime text, hardware_target text, artifact_reference text,
  metadata jsonb not null default '{}'::jsonb, created_at timestamptz not null default now(),
  unique (model_id, version_label)
);
create table public.training_runs (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  model_version_id uuid references public.model_versions(id) on delete set null,
  dataset_id uuid references public.datasets(id) on delete set null,
  status text not null default 'planned'
    check (status in ('planned','running','completed','failed','cancelled')),
  started_at timestamptz, completed_at timestamptz,
  hardware jsonb not null default '{}'::jsonb,
  configuration jsonb not null default '{}'::jsonb,
  metrics jsonb not null default '{}'::jsonb,
  artifact_reference text, notes text, created_at timestamptz not null default now()
);
create table public.evaluation_runs (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  model_version_id uuid references public.model_versions(id) on delete set null,
  dataset_id uuid references public.datasets(id) on delete set null,
  task text not null, hardware jsonb not null default '{}'::jsonb,
  metrics jsonb not null default '{}'::jsonb,
  latency_ms numeric, peak_memory_mb numeric, false_alarms_per_hour numeric,
  misses numeric, evaluation_notes text, evaluated_at timestamptz not null default now()
);
create table public.research_references (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  title text not null, authors text, publication text, published_at date,
  source_url text, connector_key text, summary text, relevance text,
  license_notes text, verified_at timestamptz,
  metadata jsonb not null default '{}'::jsonb, created_at timestamptz not null default now()
);
create table public.decisions_risks (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  record_type text not null check (record_type in ('decision','risk','assumption','open_question')),
  title text not null, description text, status text not null default 'open',
  owner text, due_at timestamptz, metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);

-- Match the lookup indexes present in the live project schema.
create index idx_workstreams_project on public.workstreams(project_id);
create index idx_datasets_project on public.datasets(project_id);
create index idx_models_project on public.model_registry(project_id);
create index idx_training_runs_project on public.training_runs(project_id);
create index idx_evaluation_runs_project on public.evaluation_runs(project_id);
create index idx_research_project on public.research_references(project_id);

alter table public.projects enable row level security;
alter table public.workstreams enable row level security;
alter table public.connector_registry enable row level security;
alter table public.equipment enable row level security;
alter table public.datasets enable row level security;
alter table public.dataset_assets enable row level security;
alter table public.model_registry enable row level security;
alter table public.model_versions enable row level security;
alter table public.training_runs enable row level security;
alter table public.evaluation_runs enable row level security;
alter table public.research_references enable row level security;
alter table public.decisions_risks enable row level security;

-- Intentionally no client policies are created by this baseline.
-- Add explicit least-privilege policies in a separately reviewed migration.
