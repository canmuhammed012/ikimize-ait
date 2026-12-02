-- İkimize Ait · update 5: the bell (notices kept for the page)

-- every notice a person was sent, kept so the page can list them under the bell
create table if not exists public.ia_inbox(
  id bigserial primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  kind text not null,
  body text not null,
  created_at timestamptz not null default now(),
  read_at timestamptz
);
create index if not exists ia_inbox_user on public.ia_inbox(user_id, id desc);
alter table public.ia_inbox enable row level security;
revoke all on public.ia_inbox from anon, authenticated;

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
    'days', plans, 'bank', coalesce((select (value->>'rev')::integer from public.ia_config where key = 'bank'), 0),
    'since', (select to_char(since, 'YYYY-MM-DD') from public.ia_spaces where id = m.space_id),
    'unread', (select count(*) from public.ia_inbox where user_id = m.user_id and read_at is null));
end $$;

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
  insert into public.ia_inbox(user_id, kind, body) values (other, p_kind, body);
  select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
    into targets from public.ia_push where user_id = other;
  return jsonb_build_object('send', jsonb_array_length(targets) > 0, 'why', case when jsonb_array_length(targets) > 0 then 'ok' else 'no-device' end,
                            'title', 'İkimize Ait', 'body', body, 'tag', p_kind, 'targets', targets);
end $$;

create or replace function public.ia_remind_plan() returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare d date := public.ia_today(); m record; body text; targets jsonb; plans jsonb := '[]'::jsonb; fresh boolean;
begin
  for m in select * from public.ia_members where remind loop
    continue when public.ia_page_done(m.space_id, m.person, d);
    insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.person, 'remind', d)
    on conflict do nothing;
    get diagnostics fresh = row_count;
    continue when not fresh;
    body := case when public.ia_page_done(m.space_id, case m.person when 'self' then 'partner' else 'self' end, d)
                 then 'Partnerin bugünün sayfasını tamamladı; seninki seni bekliyor ♡'
                 else 'Bugünün sayfası seni bekliyor ♡' end;
    insert into public.ia_inbox(user_id, kind, body) values (m.user_id, 'remind', body);
    select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
      into targets from public.ia_push where user_id = m.user_id;
    continue when jsonb_array_length(targets) = 0;
    plans := plans || jsonb_build_object('title', 'İkimize Ait', 'tag', 'remind', 'targets', targets, 'body', body);
  end loop;
  return plans;
end $$;

create or replace function public.ia_special_plan() returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare d date := public.ia_today(); s record; m record; n integer; yrs integer; body text; targets jsonb;
        plans jsonb := '[]'::jsonb; fresh boolean;
begin
  for s in select id, since from public.ia_spaces where since is not null and since < d loop
    n := d - s.since;
    yrs := extract(year from d)::integer - extract(year from s.since)::integer;
    -- 29 February is kept on 28 February in short years
    body := case when yrs >= 1 and (s.since + make_interval(years => yrs))::date = d
                   then 'Bugün ' || yrs || '. yıl dönümünüz. İyi ki ♡'
                 when n % 100 = 0 then 'Bugün birlikte ' || n || '. gününüz ♡' end;
    continue when body is null;
    for m in select * from public.ia_members where space_id = s.id loop
      insert into public.ia_notified(space_id, person, kind, day) values (s.id, m.person, 'special', d)
      on conflict do nothing;
      get diagnostics fresh = row_count;
      continue when not fresh;
      insert into public.ia_inbox(user_id, kind, body) values (m.user_id, 'special', body);
      select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
        into targets from public.ia_push where user_id = m.user_id;
      continue when jsonb_array_length(targets) = 0;
      plans := plans || jsonb_build_object('title', 'İkimize Ait', 'tag', 'special', 'targets', targets, 'body', body);
    end loop;
  end loop;
  -- birthdays: the partner hears a week before, the day before and on the day
  for m in select b.space_id, b.person, b.birthday, o.user_id as other, o.person as other_person
             from public.ia_members b join public.ia_members o on o.space_id = b.space_id and o.user_id <> b.user_id
            where b.birthday is not null loop
    body := case public.ia_next_day(m.birthday, d) - d
              when 0 then 'Bugün partnerinin doğum günü 🎂'
              when 1 then 'Yarın partnerinin doğum günü 🎁'
              when 7 then 'Partnerinin doğum gününe bir hafta kaldı 🎁' end;
    continue when body is null;
    insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.other_person, 'birthday', d)
    on conflict do nothing;
    get diagnostics fresh = row_count;
    continue when not fresh;
    insert into public.ia_inbox(user_id, kind, body) values (m.other, 'birthday', body);
    select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
      into targets from public.ia_push where user_id = m.other;
    continue when jsonb_array_length(targets) = 0;
    plans := plans || jsonb_build_object('title', 'İkimize Ait', 'tag', 'birthday', 'targets', targets, 'body', body);
  end loop;
  return plans;
end $$;

create or replace function public.ia_inbox() returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  delete from public.ia_inbox where user_id = m.user_id and created_at < now() - interval '60 days';
  return jsonb_build_object(
    'unread', (select count(*) from public.ia_inbox where user_id = m.user_id and read_at is null),
    'items', coalesce((select jsonb_agg(jsonb_build_object('id', id, 'kind', kind, 'body', body, 'read', read_at is not null,
                         'at', to_char(created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')) order by id desc)
                       from (select * from public.ia_inbox where user_id = m.user_id order by id desc limit 30) x), '[]'::jsonb));
end $$;

create or replace function public.ia_inbox_read() returns boolean
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  update public.ia_inbox set read_at = now() where user_id = m.user_id and read_at is null;
  return true;
end $$;

revoke all on function public.ia_inbox() from public, anon;
grant execute on function public.ia_inbox() to authenticated;
revoke all on function public.ia_inbox_read() from public, anon;
grant execute on function public.ia_inbox_read() to authenticated;
