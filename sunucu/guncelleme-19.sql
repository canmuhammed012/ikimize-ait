-- İkimize Ait · güncelleme 19
-- 1) mesajlara tepki, kendi mesajını silme, "yazıyor…" göstergesi  2) günaydın / iyi geceler ritüeli
-- 3) ortak hayal kumbarası  4) yıl özeti sayıları  5) yedeğe mesajlar, kumbara ve ritüeller
-- 6) gece temizliği: 30 günden eski bildirim kayıtları ve 60 günden eski okunmuş bildirimler

alter table public.ia_messages add column if not exists reacts jsonb not null default '{}'::jsonb;

create table if not exists public.ia_live(
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  person text not null check (person in ('self','partner')),
  typing_at timestamptz not null default now(),
  primary key (space_id, person)
);
alter table public.ia_live enable row level security;
revoke all on public.ia_live from anon, authenticated;

create table if not exists public.ia_rituals(
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  day date not null,
  person text not null check (person in ('self','partner')),
  kind text not null check (kind in ('morning','night')),
  created_at timestamptz not null default now(),
  primary key (space_id, day, person, kind)
);
alter table public.ia_rituals enable row level security;
revoke all on public.ia_rituals from anon, authenticated;

create table if not exists public.ia_jars(
  id bigserial primary key,
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  person text not null check (person in ('self','partner')),
  title text not null check (char_length(title) between 1 and 80),
  target numeric(14,2) not null check (target > 0 and target <= 100000000),
  unit text not null default '₺' check (unit in ('₺','€','$','£','Rp','adım','gün','puan')),
  created_at timestamptz not null default now(),
  done_at timestamptz,
  closed_at timestamptz
);
create index if not exists ia_jars_space on public.ia_jars(space_id, id desc);
alter table public.ia_jars enable row level security;
revoke all on public.ia_jars from anon, authenticated;

create table if not exists public.ia_jar_adds(
  id bigserial primary key,
  jar_id bigint not null references public.ia_jars(id) on delete cascade,
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  person text not null check (person in ('self','partner')),
  amount numeric(14,2) not null check (amount > 0 and amount <= 100000000),
  note text not null default '' check (char_length(note) <= 80),
  created_at timestamptz not null default now()
);
create index if not exists ia_jar_adds_jar on public.ia_jar_adds(jar_id, id desc);
alter table public.ia_jar_adds enable row level security;
revoke all on public.ia_jar_adds from anon, authenticated;

-- ------------------------------------------------------------------ the conversation
create or replace function public.ia_messages(p_before bigint default null) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; items jsonb; other text;
begin
  m := public.ia_member();
  other := case m.person when 'self' then 'partner' else 'self' end;
  select coalesce(jsonb_agg(jsonb_build_object('id', x.id, 'mine', x.person = m.person, 'body', x.body, 'kind', x.kind,
           'seen', x.seen_at is not null,
           'react', jsonb_build_object('mine', coalesce(x.reacts->>m.person, ''), 'theirs', coalesce(x.reacts->>other, '')),
           'at', to_char(x.created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')) order by x.id desc), '[]'::jsonb)
    into items
    from (select id, person, body, kind, seen_at, created_at, reacts from public.ia_messages
           where space_id = m.space_id and (p_before is null or id < p_before)
           order by id desc limit 40) x;
  update public.ia_messages set seen_at = now()
   where space_id = m.space_id and person <> m.person and seen_at is null;
  return jsonb_build_object('items', items,
    'more', exists (select 1 from public.ia_messages where space_id = m.space_id
                     and id < coalesce((select min((e->>'id')::bigint) from jsonb_array_elements(items) e), 0)));
end $$;

-- unread count, the last message, whether it was read, and whether the other one is typing right now
create or replace function public.ia_messages_peek() returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; last public.ia_messages; other text; typing boolean; stamp text;
begin
  m := public.ia_member();
  other := case m.person when 'self' then 'partner' else 'self' end;
  select * into last from public.ia_messages where space_id = m.space_id order by id desc limit 1;
  typing := exists (select 1 from public.ia_live l where l.space_id = m.space_id and l.person = other
                      and l.typing_at > now() - interval '7 seconds'
                      and l.typing_at > coalesce((select max(created_at) from public.ia_messages
                                                    where space_id = m.space_id and person = other), '-infinity'::timestamptz));
  -- changes whenever a message comes, goes, is read or gets an emoji: the open conversation reloads only then
  select md5(coalesce(string_agg(id::text || ':' || (seen_at is not null)::text || ':' || reacts::text, ',' order by id), ''))
    into stamp from (select id, seen_at, reacts from public.ia_messages where space_id = m.space_id order by id desc limit 40) z;
  return jsonb_build_object(
    'unread', (select count(*) from public.ia_messages where space_id = m.space_id and person <> m.person and seen_at is null),
    'typing', typing, 'stamp', stamp,
    'last', case when last.id is null then null else jsonb_build_object('id', last.id, 'mine', last.person = m.person, 'body', last.body,
             'kind', last.kind, 'seen', last.seen_at is not null,
             'at', to_char(last.created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')) end);
end $$;
revoke all on function public.ia_messages_peek() from public, anon;
grant execute on function public.ia_messages_peek() to authenticated;

create or replace function public.ia_typing() returns boolean
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  insert into public.ia_live(space_id, person, typing_at) values (m.space_id, m.person, now())
  on conflict (space_id, person) do update set typing_at = now();
  return true;
end $$;
revoke all on function public.ia_typing() from public, anon;
grant execute on function public.ia_typing() to authenticated;

-- one emoji of yours on any message; the same emoji again (or an empty one) takes it back
create or replace function public.ia_message_react(p_id bigint, p_emoji text) returns text
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; e text := btrim(coalesce(p_emoji, '')); cur text;
begin
  m := public.ia_member();
  if char_length(e) > 12 or (e <> '' and e ~ '[\x00-\x7F]') then
    raise exception 'Geçersiz tepki.' using errcode = 'P0001';
  end if;
  select reacts->>m.person into cur from public.ia_messages where id = p_id and space_id = m.space_id;
  if not found then raise exception 'Bu mesaj artık yok.' using errcode = 'P0001'; end if;
  if e = '' or e = coalesce(cur, '') then
    update public.ia_messages set reacts = reacts - m.person where id = p_id;
    return '';
  end if;
  update public.ia_messages set reacts = reacts || jsonb_build_object(m.person, e) where id = p_id;
  return e;
end $$;
revoke all on function public.ia_message_react(bigint, text) from public, anon;
grant execute on function public.ia_message_react(bigint, text) to authenticated;

-- only your own messages, and they go for both of you
create or replace function public.ia_message_delete(p_id bigint) returns boolean
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  delete from public.ia_messages where id = p_id and space_id = m.space_id and person = m.person;
  if not found then raise exception 'Sadece kendi mesajını silebilirsin.' using errcode = 'P0001'; end if;
  return true;
end $$;
revoke all on function public.ia_message_delete(bigint) from public, anon;
grant execute on function public.ia_message_delete(bigint) to authenticated;

-- ------------------------------------------------------------------ good morning / good night
-- p_day is the caller's own calendar day (after midnight a good night still belongs to the evening before),
-- so two people in different time zones each keep their own mornings and nights.
create or replace function public.ia_ritual_state(p_day text) returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; d date; other text; res jsonb := '{}'::jsonb; k text; cur date; n int; both_today boolean;
begin
  m := public.ia_member();
  other := case m.person when 'self' then 'partner' else 'self' end;
  if p_day is null or p_day !~ '^\d{4}-\d{2}-\d{2}$' then raise exception 'Geçersiz gün.' using errcode = 'P0001'; end if;
  d := p_day::date;
  if abs(d - public.ia_today()) > 2 then d := public.ia_today(); end if;
  foreach k in array array['morning', 'night'] loop
    both_today := (select count(distinct person) = 2 from public.ia_rituals where space_id = m.space_id and day = d and kind = k);
    cur := case when both_today then d else d - 1 end; n := 0;
    while (select count(distinct person) = 2 from public.ia_rituals where space_id = m.space_id and day = cur and kind = k) and n < 3660 loop
      n := n + 1; cur := cur - 1;
    end loop;
    res := res || jsonb_build_object(k, jsonb_build_object(
      'mine', exists (select 1 from public.ia_rituals where space_id = m.space_id and day = d and kind = k and person = m.person),
      'theirs', exists (select 1 from public.ia_rituals where space_id = m.space_id and day = d and kind = k and person = other),
      'streak', n,
      'total', (select count(*) from (select day from public.ia_rituals where space_id = m.space_id and kind = k
                                        group by day having count(distinct person) = 2) t)));
  end loop;
  return res || jsonb_build_object('day', to_char(d, 'YYYY-MM-DD'));
end $$;
revoke all on function public.ia_ritual_state(text) from public, anon;
grant execute on function public.ia_ritual_state(text) to authenticated;

create or replace function public.ia_ritual(p_kind text, p_day text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; d date;
begin
  m := public.ia_member();
  if p_kind not in ('morning', 'night') or p_day is null or p_day !~ '^\d{4}-\d{2}-\d{2}$' then
    raise exception 'Geçersiz istek.' using errcode = 'P0001';
  end if;
  d := p_day::date;
  if abs(d - public.ia_today()) > 2 then d := public.ia_today(); end if;
  insert into public.ia_rituals(space_id, day, person, kind) values (m.space_id, d, m.person, p_kind) on conflict do nothing;
  return public.ia_ritual_state(to_char(d, 'YYYY-MM-DD'));
end $$;
revoke all on function public.ia_ritual(text, text) from public, anon;
grant execute on function public.ia_ritual(text, text) to authenticated;

-- ------------------------------------------------------------------ the dream jar
create or replace function public.ia_jar() returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; j public.ia_jars; active jsonb := null;
begin
  m := public.ia_member();
  select * into j from public.ia_jars where space_id = m.space_id and closed_at is null order by id desc limit 1;
  if found then
    active := jsonb_build_object('id', j.id, 'title', j.title, 'target', j.target, 'unit', j.unit, 'mineStarted', j.person = m.person,
      'done', j.done_at is not null,
      'doneAt', to_char(j.done_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"'),
      'at', to_char(j.created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"'),
      'total', coalesce((select sum(amount) from public.ia_jar_adds where jar_id = j.id), 0),
      'mine', coalesce((select sum(amount) from public.ia_jar_adds where jar_id = j.id and person = m.person), 0),
      'theirs', coalesce((select sum(amount) from public.ia_jar_adds where jar_id = j.id and person <> m.person), 0),
      'count', (select count(*) from public.ia_jar_adds where jar_id = j.id),
      'adds', coalesce((select jsonb_agg(jsonb_build_object('id', a.id, 'mine', a.person = m.person, 'amount', a.amount, 'note', a.note,
                 'at', to_char(a.created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')) order by a.id desc)
                 from (select * from public.ia_jar_adds where jar_id = j.id order by id desc limit 8) a), '[]'::jsonb));
  end if;
  return jsonb_build_object('active', active,
    'done', coalesce((select jsonb_agg(jsonb_build_object('title', x.title, 'target', x.target, 'unit', x.unit,
              'at', to_char(x.done_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')) order by x.done_at desc)
              from (select * from public.ia_jars where space_id = m.space_id and done_at is not null and closed_at is not null
                     order by done_at desc limit 12) x), '[]'::jsonb));
end $$;
revoke all on function public.ia_jar() from public, anon;
grant execute on function public.ia_jar() to authenticated;

-- a new dream, or new words / a new target for the one you are filling; a finished jar is put on the shelf first
create or replace function public.ia_jar_set(p_title text, p_target numeric, p_unit text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; t text := btrim(regexp_replace(coalesce(p_title, ''), '\s+', ' ', 'g')); j public.ia_jars;
begin
  m := public.ia_member();
  if char_length(t) not between 1 and 80 or p_target is null or p_target <= 0 or p_target > 100000000
     or p_unit not in ('₺','€','$','£','Rp','adım','gün','puan') then
    raise exception 'Hayalin adını ve hedefini yaz.' using errcode = 'P0001';
  end if;
  select * into j from public.ia_jars where space_id = m.space_id and closed_at is null order by id desc limit 1;
  if found and j.done_at is null then
    update public.ia_jars set title = t, target = round(p_target, 2), unit = p_unit,
      done_at = case when coalesce((select sum(amount) from public.ia_jar_adds where jar_id = j.id), 0) >= round(p_target, 2) then now() end
     where id = j.id;
  else
    if found then update public.ia_jars set closed_at = now() where id = j.id; end if;
    insert into public.ia_jars(space_id, person, title, target, unit) values (m.space_id, m.person, t, round(p_target, 2), p_unit);
  end if;
  return public.ia_jar();
end $$;
revoke all on function public.ia_jar_set(text, numeric, text) from public, anon;
grant execute on function public.ia_jar_set(text, numeric, text) to authenticated;

create or replace function public.ia_jar_add(p_amount numeric, p_note text default '') returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; j public.ia_jars; n text := left(btrim(regexp_replace(coalesce(p_note, ''), '\s+', ' ', 'g')), 80); total numeric; finished boolean := false;
begin
  m := public.ia_member();
  if p_amount is null or p_amount <= 0 or p_amount > 100000000 then raise exception 'Bir miktar yaz.' using errcode = 'P0001'; end if;
  select * into j from public.ia_jars where space_id = m.space_id and closed_at is null and done_at is null order by id desc limit 1 for update;
  if not found then raise exception 'Önce bir hayal seçin ♡' using errcode = 'P0001'; end if;
  if exists (select 1 from public.ia_jar_adds where jar_id = j.id and person = m.person and created_at > now() - interval '3 seconds') then
    raise exception 'Biraz yavaş ♡' using errcode = 'P0001';
  end if;
  insert into public.ia_jar_adds(jar_id, space_id, person, amount, note) values (j.id, m.space_id, m.person, round(p_amount, 2), n);
  select sum(amount) into total from public.ia_jar_adds where jar_id = j.id;
  if total >= j.target then update public.ia_jars set done_at = now() where id = j.id; finished := true; end if;
  return public.ia_jar() || jsonb_build_object('finished', finished);
end $$;
revoke all on function public.ia_jar_add(numeric, text) from public, anon;
grant execute on function public.ia_jar_add(numeric, text) to authenticated;

-- take back one of your own additions (a typo in the amount, say)
create or replace function public.ia_jar_remove(p_id bigint) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; j bigint;
begin
  m := public.ia_member();
  delete from public.ia_jar_adds a using public.ia_jars x
   where a.id = p_id and a.space_id = m.space_id and a.person = m.person and x.id = a.jar_id and x.closed_at is null
  returning a.jar_id into j;
  if j is null then raise exception 'Bunu geri alamazsın.' using errcode = 'P0001'; end if;
  update public.ia_jars set done_at = null where id = j and done_at is not null
     and coalesce((select sum(amount) from public.ia_jar_adds where jar_id = j), 0) < target;
  return public.ia_jar();
end $$;
revoke all on function public.ia_jar_remove(bigint) from public, anon;
grant execute on function public.ia_jar_remove(bigint) to authenticated;

-- give up on the current jar (it is not counted as a dream come true)
create or replace function public.ia_jar_close() returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  update public.ia_jars set closed_at = now() where space_id = m.space_id and closed_at is null;
  return public.ia_jar();
end $$;
revoke all on function public.ia_jar_close() from public, anon;
grant execute on function public.ia_jar_close() to authenticated;

-- ------------------------------------------------------------------ the year in numbers (what only the server knows)
create or replace function public.ia_year(p_year int) returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; a timestamptz; b timestamptz;
begin
  m := public.ia_member();
  if p_year is null or p_year < 2020 or p_year > 2100 then raise exception 'Geçersiz yıl.' using errcode = 'P0001'; end if;
  a := make_timestamptz(p_year, 1, 1, 0, 0, 0, 'Europe/Istanbul'); b := make_timestamptz(p_year + 1, 1, 1, 0, 0, 0, 'Europe/Istanbul');
  return jsonb_build_object(
    'mine', (select count(*) from public.ia_messages where space_id = m.space_id and person = m.person and created_at >= a and created_at < b),
    'theirs', (select count(*) from public.ia_messages where space_id = m.space_id and person <> m.person and created_at >= a and created_at < b),
    'photos', (select count(*) from public.ia_messages where space_id = m.space_id and kind = 'photo' and created_at >= a and created_at < b),
    'voices', (select count(*) from public.ia_messages where space_id = m.space_id and kind = 'voice' and created_at >= a and created_at < b),
    'reacts', (select count(*) from public.ia_messages where space_id = m.space_id and reacts <> '{}'::jsonb and created_at >= a and created_at < b),
    'mornings', (select count(*) from (select day from public.ia_rituals where space_id = m.space_id and kind = 'morning'
                   and day >= make_date(p_year, 1, 1) and day < make_date(p_year + 1, 1, 1) group by day having count(distinct person) = 2) t),
    'nights', (select count(*) from (select day from public.ia_rituals where space_id = m.space_id and kind = 'night'
                   and day >= make_date(p_year, 1, 1) and day < make_date(p_year + 1, 1, 1) group by day having count(distinct person) = 2) t),
    'dreams', (select count(*) from public.ia_jars where space_id = m.space_id and done_at >= a and done_at < b),
    'first', (select to_char(min(created_at) at time zone 'Europe/Istanbul', 'YYYY-MM-DD') from public.ia_messages
               where space_id = m.space_id and created_at >= a and created_at < b));
end $$;
revoke all on function public.ia_year(int) from public, anon;
grant execute on function public.ia_year(int) to authenticated;

-- ------------------------------------------------------------------ backup: what lives only on the server
-- Messages come a page at a time (they may carry photos and voice notes); the first page also brings the jars and rituals.
create or replace function public.ia_backup_extra(p_after bigint default 0) returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; items jsonb; last_id bigint; res jsonb;
begin
  m := public.ia_member();
  select coalesce(jsonb_agg(jsonb_build_object('person', x.person, 'body', x.body, 'kind', x.kind, 'media', x.media,
           'seen', x.seen_at is not null, 'reacts', x.reacts,
           'at', to_char(x.created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"')) order by x.id), '[]'::jsonb), max(x.id)
    into items, last_id
    from (select * from public.ia_messages where space_id = m.space_id and id > coalesce(p_after, 0) order by id limit 25) x;
  res := jsonb_build_object('messages', items, 'last', coalesce(last_id, p_after),
    'more', exists (select 1 from public.ia_messages where space_id = m.space_id and id > coalesce(last_id, p_after, 0)));
  if coalesce(p_after, 0) = 0 then
    res := res || jsonb_build_object(
      'rituals', coalesce((select jsonb_agg(jsonb_build_object('day', to_char(day, 'YYYY-MM-DD'), 'person', person, 'kind', kind,
                    'at', to_char(created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'))) from public.ia_rituals where space_id = m.space_id), '[]'::jsonb),
      'jars', coalesce((select jsonb_agg(jsonb_build_object('person', j.person, 'title', j.title, 'target', j.target, 'unit', j.unit,
                    'at', to_char(j.created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
                    'done', to_char(j.done_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
                    'closed', to_char(j.closed_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
                    'adds', coalesce((select jsonb_agg(jsonb_build_object('person', a.person, 'amount', a.amount, 'note', a.note,
                               'at', to_char(a.created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"')) order by a.id)
                               from public.ia_jar_adds a where a.jar_id = j.id), '[]'::jsonb)) order by j.id)
                 from public.ia_jars j where j.space_id = m.space_id), '[]'::jsonb));
  end if;
  return res;
end $$;
revoke all on function public.ia_backup_extra(bigint) from public, anon;
grant execute on function public.ia_backup_extra(bigint) to authenticated;

-- Puts back what a backup holds and the server lacks; nothing already there is changed.
create or replace function public.ia_backup_extra_restore(p_data jsonb) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; e jsonb; a jsonb; added int := 0; ts timestamptz; jid bigint; k text; v_body text; med text;
begin
  m := public.ia_member();
  if p_data is null or jsonb_typeof(p_data) <> 'object' or octet_length(p_data::text) > 40000000 then
    raise exception 'Yedek okunamadı.' using errcode = 'P0001';
  end if;
  for e in select * from jsonb_array_elements(case when jsonb_typeof(p_data->'messages') = 'array' then p_data->'messages' else '[]'::jsonb end) limit 60 loop
    begin
      ts := (e->>'at')::timestamptz; k := coalesce(e->>'kind', 'text'); v_body := left(coalesce(e->>'body', ''), 300); med := e->>'media';
      continue when e->>'person' not in ('self', 'partner') or char_length(v_body) < 1 or ts is null or ts > now() + interval '1 day'
        or k not in ('text', 'photo', 'voice');
      if k = 'text' then med := null;
      elsif k = 'photo' and (med is null or char_length(med) > 1600000 or med !~ '^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/]+={0,2}$') then continue;
      elsif k = 'voice' and (med is null or char_length(med) > 3000000 or med !~ '^data:audio/[a-z0-9.+-]+(;codecs=[A-Za-z0-9.,"-]+)?;base64,[A-Za-z0-9+/]+={0,2}$') then continue;
      end if;
      continue when exists (select 1 from public.ia_messages where space_id = m.space_id and person = e->>'person'
                              and abs(extract(epoch from created_at - ts)) < 1 and ia_messages.body = v_body);
      insert into public.ia_messages(space_id, person, body, kind, media, created_at, seen_at, reacts)
      values (m.space_id, e->>'person', v_body, k, med, ts, case when (e->>'seen')::boolean then ts end,
              case when jsonb_typeof(e->'reacts') = 'object' and octet_length((e->'reacts')::text) < 80 then (e->'reacts') - array(
                select k2 from jsonb_object_keys(e->'reacts') as t(k2) where k2 not in ('self', 'partner')) else '{}'::jsonb end);
      added := added + 1;
    exception when others then null;
    end;
  end loop;
  for e in select * from jsonb_array_elements(case when jsonb_typeof(p_data->'rituals') = 'array' then p_data->'rituals' else '[]'::jsonb end) limit 8000 loop
    begin
      continue when e->>'person' not in ('self', 'partner') or e->>'kind' not in ('morning', 'night') or e->>'day' !~ '^\d{4}-\d{2}-\d{2}$';
      insert into public.ia_rituals(space_id, day, person, kind, created_at)
      values (m.space_id, (e->>'day')::date, e->>'person', e->>'kind', coalesce((e->>'at')::timestamptz, now())) on conflict do nothing;
    exception when others then null;
    end;
  end loop;
  for e in select * from jsonb_array_elements(case when jsonb_typeof(p_data->'jars') = 'array' then p_data->'jars' else '[]'::jsonb end) limit 200 loop
    begin
      ts := (e->>'at')::timestamptz;
      continue when exists (select 1 from public.ia_jars where space_id = m.space_id and title = e->>'title'
                              and abs(extract(epoch from created_at - ts)) < 1);
      insert into public.ia_jars(space_id, person, title, target, unit, created_at, done_at, closed_at)
      values (m.space_id, e->>'person', left(e->>'title', 80), (e->>'target')::numeric, e->>'unit', ts,
              (e->>'done')::timestamptz,
              -- a restored jar goes on the shelf when the server already has one being filled
              coalesce((e->>'closed')::timestamptz, case when exists (select 1 from public.ia_jars where space_id = m.space_id and closed_at is null) then now() end))
      returning id into jid;
      for a in select * from jsonb_array_elements(case when jsonb_typeof(e->'adds') = 'array' then e->'adds' else '[]'::jsonb end) limit 2000 loop
        insert into public.ia_jar_adds(jar_id, space_id, person, amount, note, created_at)
        values (jid, m.space_id, a->>'person', (a->>'amount')::numeric, left(coalesce(a->>'note', ''), 80), (a->>'at')::timestamptz);
      end loop;
      added := added + 1;
    exception when others then null;
    end;
  end loop;
  return jsonb_build_object('added', added);
end $$;
revoke all on function public.ia_backup_extra_restore(jsonb) from public, anon;
grant execute on function public.ia_backup_extra_restore(jsonb) to authenticated;

-- ------------------------------------------------------------------ nightly tidy-up
create or replace function public.ia_tidy() returns void
language sql security definer set search_path = public, pg_temp as $$
  delete from public.ia_notified where day < public.ia_today() - 30;
  delete from public.ia_inbox where read_at is not null and created_at < now() - interval '60 days';
  delete from public.ia_live where typing_at < now() - interval '1 day';
$$;
revoke all on function public.ia_tidy() from public, anon, authenticated;
do $do$ begin
  perform cron.schedule('ia-tidy', '23 1 * * *', 'select public.ia_tidy()');
exception when others then raise notice 'cron yok: %', sqlerrm;
end $do$;

create or replace function public.ia_push_plan(p_user uuid, p_kind text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; other uuid; body text; targets jsonb; fresh boolean; tag text := p_kind; parts text[]; once text := p_kind; msg public.ia_messages; media_msg boolean := false;
begin
  select * into m from public.ia_members where user_id = p_user;
  if not found then return jsonb_build_object('send', false, 'why', 'no-journal'); end if;
  body := case p_kind
    when 'flow' then 'Sevgilin bugünün sayfasını tamamladı. Sıra sende ♡'
    when 'note' then 'Sevgilin sana küçük bir not bıraktı ♡'
    when 'capsule' then 'Sevgilin senin için bir zaman kapsülü kapattı ✉'
    when 'relay' then 'Sevgilin bir çizime başladı; tamamlamak sende ✎'
    when 'relayDone' then 'Ortak çiziminiz tamamlandı ♡'
    when 'song' then 'Sevgilin bugünün şarkısını paylaştı ♪'
    when 'nudge' then 'Sevgilin seni bekliyor ♡ Bugünün sayfasını birlikte dolduralım.'
    when 'goal' then 'Sevgilin bu haftanın çift görevini tamamladı 🎯 Sıra sende'
    when 'morning' then 'Sevgilin sana günaydın dedi ☀️'
    when 'night' then 'Sevgilin sana iyi geceler dedi 🌙 Tatlı rüyalar'
    when 'jar' then 'Sevgilin hayal kumbaranıza bir şey ekledi 🫙'
    when 'jarNew' then 'Sevgilin yeni bir hayal kurdu 🫙 Birlikte dolduralım'
    when 'jarDone' then 'Hayal kumbaranız doldu! 🎉 Hayaliniz gerçek oluyor'
  end;
  -- love:media:<id> — a photo or a voice note just put into the conversation (ia_message_put)
  parts := regexp_match(p_kind, '^love:media:([0-9]{1,18})$');
  if parts is not null then
    select * into msg from public.ia_messages where id = parts[1]::bigint and space_id = m.space_id and person = m.person
       and kind <> 'text' and created_at > now() - interval '5 minutes';
    if found then
      tag := 'love'; media_msg := true;
      body := case msg.kind when 'photo' then '📷 Sana bir fotoğraf gönderdi' else '🎤 Sana sesli mesaj gönderdi' end;
    end if;
  end if;
  -- love:<n> — one of the ready little messages, sent at a tap (one per half hour)
  if p_kind ~ '^love:([1-9]|1[0-9]|20)$' then
    tag := 'love';
    body := (array['Seni çok seviyorum ❤️','Seni çok özlüyorum 🥺','Aklımdasın ♡','Sana sarılmak istiyorum 🤗','Sana bir öpücük gönderdim 😘',
                  'Seni düşünüyorum 💭','Seninle gurur duyuyorum ✨','Günaydın sevgilim ☀️','İyi geceler sevgilim 🌙','Her şey yolunda mı? Buradayım 🫶',
                  'Bugün çok güzelsin 😍','Seninle her şey daha güzel 🌸','Bir kahve içelim mi? ☕','Sana bir sarılma borcum var 🫂','Gülüşünü özledim 😊',
                  'Geçmiş olsun, hep yanındayım 🤍','Başaracaksın, sana inanıyorum 💪','Bu akşam film yapalım mı? 🍿','Eve varınca haber ver 🏡','Sen benim en güzel tesadüfümsün 🍀'])[substr(p_kind, 6)::int];
  end if;
  -- quiz: the other one has played today's quiz; if you have too, the results are waiting
  if p_kind = 'quiz' then
    tag := 'quiz';
    body := case when exists (select 1 from public.ia_entries o where o.space_id = m.space_id and o.day = public.ia_today()
                                 and o.person <> m.person and o.choice ~ '^[0-3]{3,4}$')
                 then 'Quiz sonuçlarınız hazır! Cevaplarınıza bakın 💞'
                 else 'Sevgilin bugünün quizini çözdü. Sıra sende 🎯' end;
  end if;
  -- love:own — a few words of one's own, written just before (ia_love_set)
  if p_kind = 'love:own' and m.love_text is not null and m.love_at > now() - interval '5 minutes' then
    tag := 'love';
    body := m.love_text;
  end if;
  -- react:<what>:<emoji>:<day> — a single emoji on something the partner shared
  parts := regexp_match(p_kind, '^react:(answer|note|photo|sketch|song|message):([^:]{1,16}):(\d{4}-\d{2}-\d{2})$');
  if parts is not null and char_length(parts[2]) between 1 and 12 and parts[2] !~ '[\x00-\x7F]' then
    tag := 'react';
    body := 'Sevgilin ' || case parts[1] when 'answer' then 'cevabına' when 'note' then 'notuna' when 'photo' then 'fotoğrafına'
                                       when 'sketch' then 'çizimine' when 'message' then 'mesajına' else 'şarkına' end || ' ' || parts[2] || ' bıraktı';
  end if;
  if body is null then return jsonb_build_object('send', false, 'why', 'unknown-kind'); end if;
  select user_id into other from public.ia_members where space_id = m.space_id and user_id <> p_user;
  if not found then return jsonb_build_object('send', false, 'why', 'alone'); end if;
  -- a note or an envelope rings every time (one per ten minutes, so fixing a typo stays quiet); a nudge once an hour
  if p_kind in ('note', 'capsule') then
    once := p_kind || ':' || to_char(now() at time zone 'Europe/Istanbul', 'HH24') || ':' || (extract(minute from now())::int / 10);
  elsif tag = 'love' then
    -- messages are a little chat now: one every ten seconds at most
    once := 'love:' || to_char(now() at time zone 'Europe/Istanbul', 'HH24:MI') || ':' || (floor(extract(second from now()))::int / 10);
  elsif p_kind = 'jar' then
    once := p_kind || ':' || to_char(now() at time zone 'Europe/Istanbul', 'HH24') || ':' || (extract(minute from now())::int / 20);
  elsif p_kind = 'nudge' then
    once := p_kind || ':' || to_char(now() at time zone 'Europe/Istanbul', 'HH24');
  end if;
  insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.person, once, public.ia_today())
  on conflict do nothing;
  get diagnostics fresh = row_count;
  if not fresh then return jsonb_build_object('send', false, 'why', 'already-today'); end if;
  insert into public.ia_inbox(user_id, kind, body) values (other, tag, body);
  -- every little message is also kept, so both of you can read the conversation back
  if tag = 'love' and not media_msg then
    insert into public.ia_messages(space_id, person, body) values (m.space_id, m.person, body);
  end if;
  select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
    into targets from public.ia_push where user_id = other;
  return jsonb_build_object('send', jsonb_array_length(targets) > 0, 'why', case when jsonb_array_length(targets) > 0 then 'ok' else 'no-device' end,
                            'title', case tag when 'flow' then 'Sayfası tamam ✨' when 'note' then 'Yeni bir not 💌' when 'capsule' then 'Zaman kapsülü ✉'
                              when 'relay' then 'Ortak çizim ✎' when 'relayDone' then 'Ortak çizim ✎' when 'song' then 'Günün şarkısı ♪'
                              when 'nudge' then 'Seni bekliyor 🫶' when 'react' then 'Yeni bir tepki 💞' when 'quiz' then 'Bugünün quizi 🎯'
                              when 'love' then 'Sevgilinden 💌' when 'goal' then 'Haftanın görevi 🎯' when 'morning' then 'Günaydın ☀️' when 'night' then 'İyi geceler 🌙'
                              when 'jar' then 'Hayal kumbaramız 🫙' when 'jarNew' then 'Yeni bir hayal 🫙' when 'jarDone' then 'Hayalimiz doldu 🎉' else 'Sevgilinden ♡' end,
                            'body', body, 'tag', tag, 'targets', targets);
end $$;
