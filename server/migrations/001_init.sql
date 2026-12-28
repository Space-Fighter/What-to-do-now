-- DayPilot's six tables. Run once: psql "$DATABASE_URL" -f migrations/001_init.sql
begin;

create table users (
  id        uuid primary key default gen_random_uuid(),
  name      text not null,
  timezone  text not null default 'Asia/Kolkata'
);

create table api_tokens (
  token_hash    text primary key,
  user_id       uuid not null references users(id),
  kind          text not null check (kind in ('agent', 'device')),
  last_used_at  timestamptz,
  revoked_at    timestamptz
);

create table schedules (
  id       uuid primary key default gen_random_uuid(),
  user_id  uuid not null references users(id),
  day      date not null,
  version  int  not null default 1,
  unique (user_id, day)
);

create table blocks (
  id           uuid primary key default gen_random_uuid(),
  schedule_id  uuid not null references schedules(id),
  start_time   time not null,
  end_time     time not null check (end_time > start_time),
  title        text not null,
  category     text not null,
  notes        text,
  deleted_at   timestamptz
);

-- Finds a day's tasks fast, and allows only one visible task per start time.
create unique index blocks_by_schedule
  on blocks (schedule_id, start_time) where deleted_at is null;

create table progress_log (
  id        uuid primary key,
  user_id   uuid not null references users(id),
  block_id  uuid not null references blocks(id),
  action    text not null check (action in ('done', 'snooze', 'skip')),
  at        timestamptz not null
);

create index progress_by_block on progress_log (block_id, at);

create table notes (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references users(id),
  body        text not null,
  created_at  timestamptz not null default now()
);

create index notes_by_user on notes (user_id, created_at);

commit;
