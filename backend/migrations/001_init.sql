-- Cold Call Copilot — initial schema (PostgreSQL / Supabase)
-- Mirrors SQLAlchemy models in backend/app/db/models.py.

create table if not exists prospects (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    name text not null,
    company text not null default '',
    role text not null default '',
    phone text not null default '',
    email text not null default '',
    notes text not null default '',
    status text not null default 'new' check (status in ('new','contacted','follow-up','closed')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);
create index if not exists ix_prospects_user_id on prospects(user_id);
create index if not exists ix_prospects_user_status on prospects(user_id, status);

create table if not exists calls (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    prospect_id uuid not null references prospects(id) on delete cascade,
    status text not null default 'active' check (status in ('active','ended')),
    started_at timestamptz not null default now(),
    ended_at timestamptz,
    outcome text,
    created_at timestamptz not null default now()
);
create index if not exists ix_calls_user_id on calls(user_id);
create index if not exists ix_calls_prospect_id on calls(prospect_id);
create index if not exists ix_calls_user_started on calls(user_id, started_at);

create table if not exists transcript_segments (
    id uuid primary key default gen_random_uuid(),
    call_id uuid not null references calls(id) on delete cascade,
    seq integer not null,
    speaker text not null check (speaker in ('rep','prospect')),
    text text not null,
    created_at timestamptz not null default now()
);
create index if not exists ix_segments_call_id on transcript_segments(call_id);
create index if not exists ix_segments_call_seq on transcript_segments(call_id, seq);

create table if not exists insights (
    id uuid primary key default gen_random_uuid(),
    call_id uuid not null references calls(id) on delete cascade,
    window_start_seq integer not null default 0,
    window_end_seq integer not null default 0,
    objection text,
    suggested_responses jsonb not null default '[]',
    talking_point text not null default '',
    sentiment text not null default 'neutral',
    confidence double precision not null default 0,
    latency_ms double precision not null default 0,
    tokens integer not null default 0,
    created_at timestamptz not null default now()
);
create index if not exists ix_insights_call_id on insights(call_id);
create index if not exists ix_insights_call_created on insights(call_id, created_at);

create table if not exists call_summaries (
    id uuid primary key default gen_random_uuid(),
    call_id uuid not null references calls(id) on delete cascade unique,
    summary text not null default '',
    key_objections jsonb not null default '[]',
    outcome text not null default '',
    next_steps jsonb not null default '[]',
    follow_up_email text not null default '',
    editable boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);
create index if not exists ix_call_summaries_call_id on call_summaries(call_id);

create table if not exists playbooks (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    name text not null,
    kind text not null default 'pitch' check (kind in ('pitch','objection')),
    content text not null default '',
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);
create index if not exists ix_playbooks_user_id on playbooks(user_id);
create index if not exists ix_playbooks_user_active on playbooks(user_id, is_active);

create table if not exists idempotency_keys (
    key text primary key,
    user_id uuid not null,
    request_hash text not null,
    response_json jsonb not null,
    status_code integer not null default 200,
    created_at timestamptz not null default now()
);
create index if not exists ix_idem_user on idempotency_keys(user_id);
