-- Per-user report history for ResearchPilot.
-- Users live in neon_auth."user" (Neon Auth). Enable Neon Auth on the branch before running this.
-- Run it in the Neon SQL Editor, or: psql "$DATABASE_URL" -f db/migrations/0001_reports.sql
--
-- Only the FastAPI backend reads and writes this table, and it filters every query by
-- the user id from the verified access token.

create table if not exists public.reports (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references neon_auth."user" (id) on delete cascade,
  thread_id     text not null unique,
  topic         text not null,
  analysts      jsonb not null default '[]'::jsonb,
  sources       jsonb not null default '[]'::jsonb,
  final_report  text not null,
  created_at    timestamptz not null default now(),
  completed_at  timestamptz not null default now()
);

create index if not exists reports_user_completed_idx
  on public.reports (user_id, completed_at desc);
