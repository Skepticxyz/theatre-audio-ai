-- DRAFT: do not apply to existing project until approval, credential review,
-- exact project slug verification, and disposable Postgres permission tests.
-- Role remains NOLOGIN; operational login/password setup is separate.
begin;
create role theatre_registry_reader nologin nosuperuser nocreatedb nocreaterole noinherit noreplication nobypassrls;
alter role theatre_registry_reader set default_transaction_read_only = on;
grant usage on schema public to theatre_registry_reader;

grant select (id, slug, name, status) on public.projects to theatre_registry_reader;
create policy theatre_registry_reader_select on public.projects
  for select to theatre_registry_reader using (slug = 'theatre-audio-ai');

grant select (project_id, slug, name, status) on public.workstreams to theatre_registry_reader;
create policy theatre_registry_reader_select on public.workstreams
  for select to theatre_registry_reader using (project_id in (select id from public.projects where slug = 'theatre-audio-ai'));

grant select (project_id, connector_key, status) on public.connector_registry to theatre_registry_reader;
create policy theatre_registry_reader_select on public.connector_registry
  for select to theatre_registry_reader using (project_id in (select id from public.projects where slug = 'theatre-audio-ai'));

grant select (project_id, model_key, name, status) on public.model_registry to theatre_registry_reader;
create policy theatre_registry_reader_select on public.model_registry
  for select to theatre_registry_reader using (project_id in (select id from public.projects where slug = 'theatre-audio-ai'));

grant select (id, project_id, name, version, verification_status) on public.datasets to theatre_registry_reader;
create policy theatre_registry_reader_select on public.datasets
  for select to theatre_registry_reader using (project_id in (select id from public.projects where slug = 'theatre-audio-ai'));

grant select (id, project_id, status, created_at) on public.training_runs to theatre_registry_reader;
create policy theatre_registry_reader_select on public.training_runs
  for select to theatre_registry_reader using (project_id in (select id from public.projects where slug = 'theatre-audio-ai'));

grant select (id, project_id, task, evaluated_at) on public.evaluation_runs to theatre_registry_reader;
create policy theatre_registry_reader_select on public.evaluation_runs
  for select to theatre_registry_reader using (project_id in (select id from public.projects where slug = 'theatre-audio-ai'));

grant select (id, project_id, title, verified_at) on public.research_references to theatre_registry_reader;
create policy theatre_registry_reader_select on public.research_references
  for select to theatre_registry_reader using (project_id in (select id from public.projects where slug = 'theatre-audio-ai'));

-- Fail migration if the role inherits PUBLIC write access or broad table reads.
-- Column SELECT grants above are intentionally not table-level SELECT grants.
do $$
declare t record; a record; allowed boolean;
begin
  for t in select tablename from pg_catalog.pg_tables where schemaname = 'public' loop
    if has_table_privilege('theatre_registry_reader', format('public.%I', t.tablename), 'SELECT')
       or has_table_privilege('theatre_registry_reader', format('public.%I', t.tablename), 'INSERT')
       or has_table_privilege('theatre_registry_reader', format('public.%I', t.tablename), 'UPDATE')
       or has_table_privilege('theatre_registry_reader', format('public.%I', t.tablename), 'DELETE')
       or has_table_privilege('theatre_registry_reader', format('public.%I', t.tablename), 'TRUNCATE')
       or has_any_column_privilege('theatre_registry_reader', format('public.%I', t.tablename), 'INSERT')
       or has_any_column_privilege('theatre_registry_reader', format('public.%I', t.tablename), 'UPDATE') then
      raise exception 'Unexpected PUBLIC or inherited registry privilege';
    end if;
    for a in select attname from pg_catalog.pg_attribute
      where attrelid = format('public.%I', t.tablename)::regclass and attnum > 0 and not attisdropped loop
      allowed := case t.tablename
        when 'projects' then a.attname in ('id', 'slug', 'name', 'status')
        when 'workstreams' then a.attname in ('project_id', 'slug', 'name', 'status')
        when 'connector_registry' then a.attname in ('project_id', 'connector_key', 'status')
        when 'model_registry' then a.attname in ('project_id', 'model_key', 'name', 'status')
        when 'datasets' then a.attname in ('id', 'project_id', 'name', 'version', 'verification_status')
        when 'training_runs' then a.attname in ('id', 'project_id', 'status', 'created_at')
        when 'evaluation_runs' then a.attname in ('id', 'project_id', 'task', 'evaluated_at')
        when 'research_references' then a.attname in ('id', 'project_id', 'title', 'verified_at')
        else false end;
      if has_column_privilege('theatre_registry_reader', format('public.%I', t.tablename), a.attname, 'SELECT') <> allowed then
        raise exception 'Unexpected effective registry column privilege';
      end if;
    end loop;
  end loop;
end $;
commit;
