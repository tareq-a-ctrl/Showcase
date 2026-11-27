-- Draft only: apply to a dedicated Sentinel Frontier project after project selection and auth setup.
create table public.sentinel_v4_saves (
  user_id uuid primary key references auth.users(id) on delete cascade,
  progress jsonb not null check (jsonb_typeof(progress) = 'object' and octet_length(progress::text) <= 65536),
  super_hard_unlocked boolean not null default false,
  updated_at timestamptz not null default now()
);
alter table public.sentinel_v4_saves enable row level security;
revoke all on public.sentinel_v4_saves from anon, authenticated;
grant select, insert, update on public.sentinel_v4_saves to authenticated;
create policy sentinel_save_read on public.sentinel_v4_saves for select to authenticated using ((select auth.uid()) = user_id);
create policy sentinel_save_insert on public.sentinel_v4_saves for insert to authenticated with check ((select auth.uid()) = user_id);
create policy sentinel_save_update on public.sentinel_v4_saves for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
-- Public scores contain only generated opaque aliases and verified non-combat challenge scores.
create table public.sentinel_v4_scores (
  pilot_alias text primary key check (pilot_alias ~ '^Pilot-[0-9A-F]{12}$'),
  score bigint not null check (score >= 0)
);
alter table public.sentinel_v4_scores enable row level security;
revoke all on public.sentinel_v4_scores from anon, authenticated;
grant select on public.sentinel_v4_scores to anon, authenticated;
create policy sentinel_score_read on public.sentinel_v4_scores for select to anon, authenticated using (true);
-- No browser writes to ranked scores. Server-authoritative validation is required before publication.
