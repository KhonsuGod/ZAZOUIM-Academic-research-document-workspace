create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  username text,
  role text not null default 'user' check (role in ('user', 'owner')),
  created_at timestamptz not null default now()
);

create table if not exists public.projects (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references public.profiles(id) on delete cascade,
  title text not null,
  workflow text not null default 'general',
  current_step text not null default 'setup',
  status text not null default 'active',
  last_action text not null default 'Project dibuat',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.project_events (
  id bigint generated always as identity primary key,
  project_id uuid not null references public.projects(id) on delete cascade,
  event_type text not null,
  payload jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.jobs (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  job_type text not null,
  status text not null default 'queued' check (status in ('queued', 'running', 'success', 'failed', 'cancelled')),
  payload jsonb not null default '{}'::jsonb,
  result jsonb,
  error text,
  created_at timestamptz not null default now(),
  started_at timestamptz,
  finished_at timestamptz
);

create table if not exists public.telegram_links (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  telegram_id text not null unique,
  created_at timestamptz not null default now()
);

alter table public.profiles enable row level security;
alter table public.projects enable row level security;
alter table public.project_events enable row level security;
alter table public.jobs enable row level security;
alter table public.telegram_links enable row level security;

create policy "profile owner can read" on public.profiles for select using (auth.uid() = id);
create policy "user reads own projects" on public.projects for select using (auth.uid() = owner_id);
create policy "user creates own projects" on public.projects for insert with check (auth.uid() = owner_id);
create policy "user updates own projects" on public.projects for update using (auth.uid() = owner_id);
create policy "user reads own events" on public.project_events for select using (exists (select 1 from public.projects p where p.id = project_id and p.owner_id = auth.uid()));
create policy "user reads own jobs" on public.jobs for select using (exists (select 1 from public.projects p where p.id = project_id and p.owner_id = auth.uid()));
create policy "user reads own telegram link" on public.telegram_links for select using (auth.uid() = user_id);

create or replace function public.handle_new_user() returns trigger language plpgsql security definer set search_path = public as $$
begin insert into public.profiles (id, username) values (new.id, new.raw_user_meta_data ->> 'username'); return new; end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users for each row execute procedure public.handle_new_user();
