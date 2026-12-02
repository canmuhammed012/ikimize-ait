-- İkimize Ait · update 3: song of the day, evening reminder, a year of daily content

alter table public.ia_entries add column if not exists song text not null default '';
alter table public.ia_members add column if not exists remind boolean not null default true;

-- The year's worth of daily content: quotes, questions and the three quiz slots.
create table if not exists public.ia_bank(
  id integer primary key,
  kind text not null check (kind in ('quote','question','quizA','quizB','quizK')),
  body jsonb not null,
  active boolean not null default true
);
-- What each journal was dealt on each day, so nothing comes up twice.
create table if not exists public.ia_days(
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  day date not null,
  quote integer, question integer, quiz_a integer, quiz_b integer, quiz_k integer,
  primary key (space_id, day)
);
alter table public.ia_bank enable row level security;
alter table public.ia_days enable row level security;
revoke all on public.ia_bank, public.ia_days from anon, authenticated;

-- Where the signed-in account stands: in a journal or not, as whom, and
-- (for the person who started it) the invite code while the other seat is empty.
create or replace function public.ia_status() returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; uid uuid := auth.uid(); s public.ia_spaces; paired boolean;
begin
  if uid is null then
    raise exception 'Giriş yapman gerekiyor.' using errcode = 'P0001';
  end if;
  select * into m from public.ia_members where user_id = uid;
  if not found then
    return jsonb_build_object('member', false);
  end if;
  select * into s from public.ia_spaces where id = m.space_id;
  select count(*) = 2 into paired from public.ia_members where space_id = m.space_id;
  return jsonb_build_object('member', true, 'person', m.person, 'together', paired, 'remind', m.remind,
                            'invite', case when m.person = 'self' and not paired then s.invite_code end);
end $$;

-- One item of a kind this journal has not seen yet, at random; once everything
-- has been seen, the one it saw longest ago.
create or replace function public.ia_pick(p_space uuid, p_kind text) returns integer
language sql volatile set search_path = public, pg_temp as $$
  select b.id
    from public.ia_bank b
    left join lateral (
      select max(d.day) as last from public.ia_days d
       where d.space_id = p_space
         and b.id = case p_kind when 'quote' then d.quote when 'question' then d.question
                                when 'quizA' then d.quiz_a when 'quizB' then d.quiz_b else d.quiz_k end
    ) used on true
   where b.kind = p_kind and b.active
   order by used.last asc nulls first, random()
   limit 1
$$;

create or replace function public.ia_plan_day(p_space uuid, p_day date) returns void
language plpgsql security definer set search_path = public, pg_temp as $$
begin
  if exists (select 1 from public.ia_days where space_id = p_space and day = p_day) then return; end if;
  if not exists (select 1 from public.ia_bank where active) then return; end if;
  -- a day that already began with the page's built-in set keeps it
  if exists (select 1 from public.ia_entries where space_id = p_space and day = p_day) then return; end if;
  insert into public.ia_days(space_id, day, quote, question, quiz_a, quiz_b, quiz_k)
  values (p_space, p_day, public.ia_pick(p_space, 'quote'), public.ia_pick(p_space, 'question'),
          public.ia_pick(p_space, 'quizA'), public.ia_pick(p_space, 'quizB'), public.ia_pick(p_space, 'quizK'))
  on conflict do nothing;
end $$;

create or replace function public.ia_journal() returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; result jsonb; plans jsonb;
begin
  m := public.ia_member();
  perform public.ia_plan_day(m.space_id, public.ia_today());
  select coalesce(jsonb_object_agg(to_char(d.day, 'YYYY-MM-DD'),
           jsonb_build_array(d.quote, d.question, d.quiz_a, d.quiz_b, d.quiz_k)), '{}'::jsonb)
    into plans from public.ia_days d where d.space_id = m.space_id;
  select coalesce(jsonb_agg(jsonb_build_object(
           'day', to_char(e.day, 'YYYY-MM-DD'),
           'mine', e.person = m.person,
           'mood', e.mood,
           'note', e.note,
           'song', e.song,
           'hasAnswer', e.answer <> '',
           -- the other person's answer unlocks only after you have answered that day
           'answer', case when e.person = m.person or coalesce(mine.answer, '') <> '' then e.answer else '' end,
           'hasQuiz', e.choice ~ '^[0-3]{3,4}$',
           'legacyQuiz', e.choice ~ '^[0-3]{3}$',
           'choice', case when e.person = m.person or coalesce(mine.choice, '') ~ '^[0-3]{3,4}$' then e.choice else '' end
         ) order by e.day desc, e.person), '[]'::jsonb)
    into result
    from public.ia_entries e
    left join public.ia_entries mine
      on mine.space_id = e.space_id and mine.day = e.day and mine.person = m.person
   where e.space_id = m.space_id;
  return jsonb_build_object('today', to_char(public.ia_today(), 'YYYY-MM-DD'), 'person', m.person, 'rows', result,
    'days', plans, 'bank', coalesce((select (value->>'rev')::integer from public.ia_config where key = 'bank'), 0));
end $$;

create or replace function public.ia_save(p_day text, p_field text, p_value text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare
  m public.ia_members;
  d date := public.ia_today();
  v text := regexp_replace(coalesce(p_value, ''), '^\s+|\s+$', '', 'g');
begin
  m := public.ia_member();
  if p_day is distinct from to_char(d, 'YYYY-MM-DD') then
    raise exception 'Gün değişti. Sayfayı yenileyip tekrar dene.' using errcode = 'P0001';
  end if;
  if v = '' then
    raise exception 'Boş kayıt gönderilemez.' using errcode = 'P0001';
  end if;
  if p_field = 'mood' then
    if v not in ('huzurlu', 'mutlu', 'dalgın', 'yorgun', 'üzgün') then
      raise exception 'Geçersiz ruh hali.' using errcode = 'P0001';
    end if;
  elsif p_field = 'answer' then
    if char_length(v) > 600 then raise exception 'Cevap çok uzun.' using errcode = 'P0001'; end if;
  elsif p_field = 'note' then
    if char_length(v) > 240 then raise exception 'Not çok uzun.' using errcode = 'P0001'; end if;
  elsif p_field = 'choice' then
    if v !~ '^[0-3]{3,4}$' then raise exception 'Geçersiz quiz cevabı.' using errcode = 'P0001'; end if;
  elsif p_field = 'song' then
    if char_length(v) > 300 or v !~ '^https://((www|m|music)\.)?youtube\.com/\S+$|^https://youtu\.be/\S+$|^https://open\.spotify\.com/\S+$|^https://spotify\.(link|app\.link)/\S+$' then
      raise exception 'Yalnızca YouTube ya da Spotify bağlantısı paylaşılabilir.' using errcode = 'P0001';
    end if;
  else
    raise exception 'Geçersiz alan.' using errcode = 'P0001';
  end if;

  insert into public.ia_entries(space_id, day, person) values (m.space_id, d, m.person)
  on conflict do nothing;

  if p_field = 'mood' then
    update public.ia_entries set mood = v, updated_at = now() where space_id = m.space_id and day = d and person = m.person;
  elsif p_field = 'answer' then
    update public.ia_entries set answer = v, updated_at = now() where space_id = m.space_id and day = d and person = m.person;
  elsif p_field = 'note' then
    update public.ia_entries set note = v, updated_at = now() where space_id = m.space_id and day = d and person = m.person;
  elsif p_field = 'song' then
    update public.ia_entries set song = v, updated_at = now() where space_id = m.space_id and day = d and person = m.person;
  else
    -- a finished quiz cannot be re-answered
    update public.ia_entries set choice = v, updated_at = now()
     where space_id = m.space_id and day = d and person = m.person and choice !~ '^[0-3]{3,4}$';
  end if;
  return public.ia_journal();
end $$;

-- Who should hear about what p_user just did, and in which words. Server only.
create or replace function public.ia_push_plan(p_user uuid, p_kind text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; other uuid; body text; targets jsonb; fresh boolean;
begin
  select * into m from public.ia_members where user_id = p_user;
  if not found then return jsonb_build_object('send', false, 'why', 'no-journal'); end if;
  body := case p_kind
    when 'flow' then 'Partnerin bugünün sayfasını tamamladı. Sıra sende ♡'
    when 'note' then 'Partnerin sana küçük bir not bıraktı ♡'
    when 'capsule' then 'Partnerin senin için bir zaman kapsülü kapattı ✉'
    when 'relay' then 'Partnerin bir çizime başladı; tamamlamak sende ✎'
    when 'relayDone' then 'Ortak çiziminiz tamamlandı ♡'
    when 'song' then 'Partnerin bugünün şarkısını paylaştı ♪'
  end;
  if body is null then return jsonb_build_object('send', false, 'why', 'unknown-kind'); end if;
  select user_id into other from public.ia_members where space_id = m.space_id and user_id <> p_user;
  if not found then return jsonb_build_object('send', false, 'why', 'alone'); end if;
  insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.person, p_kind, public.ia_today())
  on conflict do nothing;
  get diagnostics fresh = row_count;
  if not fresh then return jsonb_build_object('send', false, 'why', 'already-today'); end if;
  select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
    into targets from public.ia_push where user_id = other;
  return jsonb_build_object('send', jsonb_array_length(targets) > 0, 'why', case when jsonb_array_length(targets) > 0 then 'ok' else 'no-device' end,
                            'title', 'İkimize Ait', 'body', body, 'tag', p_kind, 'targets', targets);
end $$;

-- Each person can switch their own evening reminder on or off.
create or replace function public.ia_set_remind(p_on boolean) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  update public.ia_members set remind = coalesce(p_on, true) where user_id = m.user_id;
  return public.ia_status();
end $$;

-- Has this person finished today's page (the six required steps)?
create or replace function public.ia_page_done(p_space uuid, p_person text, p_day date) returns boolean
language sql stable set search_path = public, pg_temp as $$
  select exists (select 1 from public.ia_entries e
                  where e.space_id = p_space and e.person = p_person and e.day = p_day
                    and e.mood <> '' and e.answer <> '' and e.note <> '' and e.choice ~ '^[0-3]{3,4}$')
     and (select count(*) from public.ia_records r
           where r.space_id = p_space and not r.deleted
             and r.id in (to_char(p_day, 'YYYY-MM-DD') || '/' || p_person || '/photo',
                          to_char(p_day, 'YYYY-MM-DD') || '/' || p_person || '/sketch')) = 2
$$;

-- The evening round: everyone whose page is still open today, who wants reminders,
-- has a device, and has not been reminded yet today. Server only.
create or replace function public.ia_remind_plan() returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare d date := public.ia_today(); m record; partner_done boolean; targets jsonb; plans jsonb := '[]'::jsonb; fresh boolean;
begin
  for m in select * from public.ia_members where remind loop
    continue when public.ia_page_done(m.space_id, m.person, d);
    select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
      into targets from public.ia_push where user_id = m.user_id;
    continue when jsonb_array_length(targets) = 0;
    insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.person, 'remind', d)
    on conflict do nothing;
    get diagnostics fresh = row_count;
    continue when not fresh;
    partner_done := public.ia_page_done(m.space_id, case m.person when 'self' then 'partner' else 'self' end, d);
    plans := plans || jsonb_build_object('title', 'İkimize Ait', 'tag', 'remind', 'targets', targets,
      'body', case when partner_done then 'Partnerin bugünün sayfasını tamamladı; seninki seni bekliyor ♡'
                   else 'Bugünün sayfası seni bekliyor ♡' end);
  end loop;
  return plans;
end $$;

insert into public.ia_config(key, value)
values ('cron', jsonb_build_object('secret', replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '')))
on conflict (key) do nothing;

create or replace function public.ia_cron_ok(p_secret text) returns boolean
language sql stable security definer set search_path = public, pg_temp as $$
  select coalesce((select value->>'secret' = p_secret from public.ia_config where key = 'cron'), false)
$$;

-- The whole content set, for a page whose built-in copy is older than the server's.
create or replace function public.ia_bank_get() returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
begin
  perform public.ia_member();
  return jsonb_build_object(
    'rev', coalesce((select (value->>'rev')::integer from public.ia_config where key = 'bank'), 0),
    'items', coalesce((select jsonb_agg(jsonb_build_array(id, kind, body, active) order by id) from public.ia_bank), '[]'::jsonb));
end $$;

-- Takes a content file ({rev, items:[[id, kind, body], …]}), checks every line of it,
-- and replaces the set when it is newer. Returns the revision now in place, or 0.
create or replace function public.ia_bank_apply(p jsonb) returns integer
language plpgsql security definer set search_path = public, pg_temp as $$
declare current integer := coalesce((select (value->>'rev')::integer from public.ia_config where key = 'bank'), 0); r integer;
begin
  if p is null or jsonb_typeof(p) <> 'object' or jsonb_typeof(p->'items') <> 'array'
     or coalesce(p->>'rev', '') !~ '^[0-9]{1,6}$' then return 0; end if;
  r := (p->>'rev')::integer;
  if r <= current or jsonb_array_length(p->'items') not between 50 and 20000 then return 0; end if;
  if exists (
    select 1 from jsonb_array_elements(p->'items') x
     where jsonb_typeof(x) <> 'array' or jsonb_array_length(x) < 3
        or coalesce(x->>0, '') !~ '^[0-9]{1,6}$'
        or coalesce(x->>1, '') not in ('quote','question','quizA','quizB','quizK')
        or case when x->>1 in ('quote','question')
                then jsonb_typeof(x->2) <> 'string' or char_length(x->>2) not between 3 and 300
                else jsonb_typeof(x->2) <> 'array' or jsonb_array_length(x->2) <> 5
                     or exists (select 1 from jsonb_array_elements(x->2) o
                                 where jsonb_typeof(o) <> 'string' or char_length(o#>>'{}') not between 1 and 200) end
  ) then return 0; end if;
  if (select count(distinct x->>0) from jsonb_array_elements(p->'items') x) <> jsonb_array_length(p->'items') then return 0; end if;
  insert into public.ia_bank(id, kind, body)
  select (x->>0)::integer, x->>1, x->2 from jsonb_array_elements(p->'items') x
  on conflict (id) do update set kind = excluded.kind, body = excluded.body, active = true;
  update public.ia_bank set active = false
   where active and id not in (select (x->>0)::integer from jsonb_array_elements(p->'items') x);
  insert into public.ia_config(key, value) values ('bank', jsonb_build_object('rev', r))
  on conflict (key) do update set value = excluded.value;
  return r;
end $$;

-- Run by the scheduler: reads the answer to the last request for the content file,
-- applies it if it is newer, and asks for the file again for next time.
create or replace function public.ia_bank_sync() returns text
language plpgsql security definer set search_path = public, pg_temp as $$
declare st jsonb := coalesce((select value from public.ia_config where key = 'bank_sync'), '{}'::jsonb);
        answer record; applied integer := 0; outcome text := 'no answer yet';
begin
  if coalesce(st->>'url', '') !~ '^https://' then return 'no address'; end if;
  if st ? 'request' then
    select status_code, content into answer from net._http_response where id = (st->>'request')::bigint;
    if found then
      if answer.status_code = 200 then
        begin
          applied := public.ia_bank_apply(answer.content::jsonb);
          outcome := case when applied > 0 then 'applied ' || applied else 'nothing newer' end;
        exception when others then outcome := 'unreadable file';
        end;
      else outcome := 'status ' || coalesce(answer.status_code::text, '?');
      end if;
    end if;
  end if;
  st := st || jsonb_build_object('request', net.http_get(url := st->>'url'), 'last', outcome, 'at', now());
  insert into public.ia_config(key, value) values ('bank_sync', st)
  on conflict (key) do update set value = excluded.value;
  return outcome;
end $$;

revoke all on function public.ia_set_remind(boolean) from public, anon;
grant execute on function public.ia_set_remind(boolean) to authenticated;
revoke all on function public.ia_page_done(uuid, text, date) from public, anon, authenticated;
revoke all on function public.ia_remind_plan() from public, anon, authenticated;
revoke all on function public.ia_cron_ok(text) from public, anon, authenticated;
grant execute on function public.ia_remind_plan() to service_role;
grant execute on function public.ia_cron_ok(text) to service_role;

revoke all on function public.ia_pick(uuid, text) from public, anon, authenticated;
revoke all on function public.ia_plan_day(uuid, date) from public, anon, authenticated;
revoke all on function public.ia_bank_apply(jsonb) from public, anon, authenticated;
revoke all on function public.ia_bank_sync() from public, anon, authenticated;
revoke all on function public.ia_bank_get() from public, anon;
grant execute on function public.ia_bank_get() to authenticated;
