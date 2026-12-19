-- Row Level Security: users can only access their own rows.
-- Run after 001_init.sql on Supabase (auth.uid() available there).

do $$
declare t text;
begin
  foreach t in array array['prospects','calls','playbooks','idempotency_keys'] loop
    execute format('alter table %I enable row level security', t);
    execute format(
      'create policy %I on %I for all using (user_id = auth.uid()::text) with check (user_id = auth.uid()::text)',
      t || '_owner', t);
  end loop;
end $$;

alter table transcript_segments enable row level security;
alter table insights enable row level security;
alter table call_summaries enable row level security;

create policy transcript_owner on transcript_segments for all
  using (exists (select 1 from calls c where c.id = call_id and c.user_id = auth.uid()::text))
  with check (exists (select 1 from calls c where c.id = call_id and c.user_id = auth.uid()::text));

create policy insights_owner on insights for all
  using (exists (select 1 from calls c where c.id = call_id and c.user_id = auth.uid()::text))
  with check (exists (select 1 from calls c where c.id = call_id and c.user_id = auth.uid()::text));

create policy summaries_owner on call_summaries for all
  using (exists (select 1 from calls c where c.id = call_id and c.user_id = auth.uid()::text))
  with check (exists (select 1 from calls c where c.id = call_id and c.user_id = auth.uid()::text));
