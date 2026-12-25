-- İkimize Ait · güncelleme 20
-- 1) mesajlar beklemeden: önce kaydedilir, bildirim arkadan gider (ia_message_send)
-- 2) canlı ekran: ia_pulse bir şey değişene kadar (en çok birkaç saniye) bekler, değişince hemen döner
-- 3) çift puanı ve seviye: ia_xp (her şey sunucudaki kayıtlardan hesaplanır, iki telefonda aynı çıkar)
-- 4) zamanlı bildirimler: gece 00:00 yeni gün, 14:00 küçük hatırlatma, 21:00 kalan adımlar (ia_remind_plan saate bakar)

-- ------------------------------------------------------------------ 5) the daily game: ten questions, once a day each
create table if not exists public.ia_games (
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  day date not null,
  person text not null check (person in ('self', 'partner')),
  qset text not null,
  picks text not null,
  secs jsonb not null default '[]'::jsonb,
  score int not null,
  created_at timestamptz not null default now(),
  primary key (space_id, day, person));
alter table public.ia_games enable row level security;
revoke all on public.ia_games from public, anon, authenticated;

-- the game is played together: one host opens it, the other says ready, both run on the same clock
create table if not exists public.ia_game_live (
  space_id uuid primary key references public.ia_spaces(id) on delete cascade,
  day date not null,
  host text not null check (host in ('self', 'partner')),
  status text not null check (status in ('waiting', 'started', 'cancelled')),
  attempt int not null default 1,
  qset text not null,
  start_at timestamptz,
  picks jsonb not null default '{}'::jsonb,
  cancelled_by text,
  updated_at timestamptz not null default now());
alter table public.ia_game_live enable row level security;
revoke all on public.ia_game_live from public, anon, authenticated;

-- every question that was really asked stays asked: the next games choose among the rest
create table if not exists public.ia_game_seen (
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  qid text not null,
  at timestamptz not null default now(),
  primary key (space_id, qid));
alter table public.ia_game_seen enable row level security;
revoke all on public.ia_game_seen from public, anon, authenticated;

-- ------------------------------------------------------------------ 1) a message is stored at once
create or replace function public.ia_message_send(p_body text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; b text := btrim(regexp_replace(coalesce(p_body, ''), '\s+', ' ', 'g')); msg public.ia_messages;
begin
  m := public.ia_member();
  if char_length(b) not between 1 and 300 then raise exception 'Mesaj 1–300 karakter olmalı.' using errcode = 'P0001'; end if;
  -- the same words twice within a second are one tap counted twice
  select * into msg from public.ia_messages
   where space_id = m.space_id and person = m.person and body = b and kind = 'text' and created_at > now() - interval '1 second'
   order by id desc limit 1;
  if not found then
    insert into public.ia_messages(space_id, person, body) values (m.space_id, m.person, b) returning * into msg;
  end if;
  return jsonb_build_object('id', msg.id, 'at', to_char(msg.created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"'));
end $$;
revoke all on function public.ia_message_send(text) from public, anon;
grant execute on function public.ia_message_send(text) to authenticated;

-- ------------------------------------------------------------------ 2) the live screen
-- Returns at once when the stamp the page has is old; otherwise waits (at most p_wait seconds, never more than 6)
-- for anything to change: pages, pictures, messages (and their emoji or read marks), the bell, rituals, the jar,
-- the other one typing.
create or replace function public.ia_pulse(p_stamp text default '', p_wait numeric default 4) returns jsonb
language plpgsql volatile security definer set search_path = public, pg_temp as $$
declare m public.ia_members; other text; t0 timestamptz := clock_timestamp(); parts jsonb; st text; typing boolean;
        wait_for interval := make_interval(secs => least(greatest(coalesce(p_wait, 0), 0), 6));
begin
  m := public.ia_member();
  other := case m.person when 'self' then 'partner' else 'self' end;
  loop
    parts := jsonb_build_object(
      'rec', (select rev from public.ia_spaces where id = m.space_id),
      'ent', (select count(*) || ':' || coalesce(to_char(max(updated_at), 'YYYYMMDDHH24MISSUS'), '') from public.ia_entries where space_id = m.space_id),
      'msg', (select md5(coalesce(string_agg(id::text || ':' || (seen_at is not null)::text || ':' || reacts::text, ',' order by id), ''))
                from (select id, seen_at, reacts from public.ia_messages where space_id = m.space_id order by id desc limit 40) z),
      'inb', (select coalesce(max(id), 0) || ':' || count(*) filter (where read_at is null) from public.ia_inbox where user_id = m.user_id),
      'rit', (select count(*) from public.ia_rituals where space_id = m.space_id),
      'jar', (select coalesce(max(id), 0) || ':' || count(*) from public.ia_jar_adds where space_id = m.space_id) || '/' ||
             (select count(*) || ':' || count(done_at) || ':' || count(closed_at) || ':' || coalesce(max(md5(title || target::text)), '') from public.ia_jars where space_id = m.space_id),
      'gam', (select count(*) from public.ia_games where space_id = m.space_id) || '/' ||
             coalesce((select md5(status || attempt || coalesce(start_at::text, '') || picks::text || updated_at::text) from public.ia_game_live where space_id = m.space_id), ''),
      'mem', (select md5(coalesce(string_agg(person || ':' || coalesce(love_at::text, ''), ',' order by person), '')) from public.ia_members where space_id = m.space_id));
    typing := exists (select 1 from public.ia_live l where l.space_id = m.space_id and l.person = other
                        and l.typing_at > now() - interval '7 seconds'
                        and l.typing_at > coalesce((select max(created_at) from public.ia_messages
                                                      where space_id = m.space_id and person = other), '-infinity'::timestamptz));
    st := left(md5(parts::text), 16) || case when typing then 't' else '' end;
    exit when st is distinct from coalesce(p_stamp, '') or clock_timestamp() - t0 >= wait_for;
    perform pg_sleep(0.3);
  end loop;
  return parts || jsonb_build_object('stamp', st, 'typing', typing);
end $$;
revoke all on function public.ia_pulse(text, numeric) from public, anon;
grant execute on function public.ia_pulse(text, numeric) to authenticated;

-- ------------------------------------------------------------------ 3) couple points and today's three couple quests
-- Everything comes from what is already stored, so both phones always agree and nothing can be counted twice.
create or replace function public.ia_xp() returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; s uuid; d date := public.ia_today(); total int := 0; mine int := 0; theirs int := 0; today_xp int := 0;
        r record; q jsonb;
begin
  m := public.ia_member(); s := m.space_id;
  for r in
    with e as (
      select day, person, (mood <> '')::int * 10 + (answer <> '')::int * 10 + (note <> '')::int * 10
                          + (choice ~ '^[0-3]{3,4}$')::int * 10 + (song <> '')::int * 5 as xp
        from public.ia_entries where space_id = s),
    pic as (
      select left(id, 10)::date as day, split_part(id, '/', 2) as person, count(*) * 10 as xp
        from public.ia_records where space_id = s and not deleted and id ~ '^\d{4}-\d{2}-\d{2}/(self|partner)/(photo|sketch)$'
       group by 1, 2),
    pages as (
      select day, 'both' as person, 30 as xp from (select distinct day from public.ia_entries where space_id = s) x
       where public.ia_page_done(s, 'self', day) and public.ia_page_done(s, 'partner', day)),
    rit as (
      select day, person, count(*) * 5 as xp from public.ia_rituals where space_id = s group by 1, 2
      union all
      select day, 'both', count(*) * 10 from (select day, kind from public.ia_rituals where space_id = s
                                               group by 1, 2 having count(distinct person) = 2) y group by 1),
    msg as (
      select (created_at at time zone 'Europe/Istanbul')::date as day, person, least(count(*), 10) * 2 as xp
        from public.ia_messages where space_id = s group by 1, 2),
    jar as (
      select (created_at at time zone 'Europe/Istanbul')::date as day, person, least(count(*), 3) * 5 as xp
        from public.ia_jar_adds where space_id = s group by 1, 2
      union all
      select (done_at at time zone 'Europe/Istanbul')::date, 'both', 100 from public.ia_jars where space_id = s and done_at is not null),
    plans as (
      select (data->>'day')::date as day, coalesce(nullif(person, ''), 'both') as person, case when id ~ '/g-(self|partner)$' then 25 else 15 end as xp
        from public.ia_records where space_id = s and not deleted and kind = 'plan' and coalesce(data->>'day', '') ~ '^\d{4}-\d{2}-\d{2}$'
         and coalesce((data->>'done')::boolean, false)),
    games as (
      select day, person, 10 + score / 5 as xp from public.ia_games where space_id = s
      union all
      select day, 'both', 20 from public.ia_games where space_id = s group by day having count(*) = 2),
    quests as (
      -- a day where both said good morning or good night, and a day where both wrote at least one message
      select day, 'both' as person, 20 as xp from public.ia_rituals where space_id = s group by day having count(distinct person) = 2
      union all
      select (created_at at time zone 'Europe/Istanbul')::date, 'both', 20 from public.ia_messages where space_id = s
       group by 1 having count(distinct person) = 2)
    select day, person, sum(xp)::int as xp from (
      select * from e union all select * from pic union all select * from pages union all select * from rit
      union all select * from msg union all select * from jar union all select * from plans union all select * from games union all select * from quests) all_xp
     group by 1, 2
  loop
    total := total + r.xp;
    if r.person = m.person then mine := mine + r.xp; elsif r.person <> 'both' then theirs := theirs + r.xp; end if;
    if r.day = d then today_xp := today_xp + r.xp; end if;
  end loop;
  q := jsonb_build_object(
    'page', jsonb_build_object('mine', public.ia_page_done(s, m.person, d), 'theirs', public.ia_page_done(s, case m.person when 'self' then 'partner' else 'self' end, d)),
    'ritual', jsonb_build_object(
      'mine', exists (select 1 from public.ia_rituals where space_id = s and person = m.person and (created_at at time zone 'Europe/Istanbul')::date = d),
      'theirs', exists (select 1 from public.ia_rituals where space_id = s and person <> m.person and (created_at at time zone 'Europe/Istanbul')::date = d)),
    'game', jsonb_build_object(
      'mine', exists (select 1 from public.ia_games where space_id = s and person = m.person and day = d),
      'theirs', exists (select 1 from public.ia_games where space_id = s and person <> m.person and day = d)),
    'message', jsonb_build_object(
      'mine', exists (select 1 from public.ia_messages where space_id = s and person = m.person and (created_at at time zone 'Europe/Istanbul')::date = d),
      'theirs', exists (select 1 from public.ia_messages where space_id = s and person <> m.person and (created_at at time zone 'Europe/Istanbul')::date = d)));
  return jsonb_build_object('total', total, 'mine', mine, 'theirs', theirs, 'today', today_xp, 'quests', q, 'day', to_char(d, 'YYYY-MM-DD'));
end $$;
revoke all on function public.ia_xp() from public, anon;
grant execute on function public.ia_xp() to authenticated;

-- ------------------------------------------------------------------ 4) the scheduled rounds
-- What is still missing from someone's page today, in words.
create or replace function public.ia_steps_left(p_space uuid, p_person text, p_day date) returns text[]
language sql stable set search_path = public, pg_temp as $$
  select array_remove(array[
    case when coalesce(e.mood, '') = '' then 'ruh hâli' end,
    case when coalesce(e.answer, '') = '' then 'günün sorusu' end,
    case when coalesce(e.choice, '') !~ '^[0-3]{3,4}$' then 'quiz' end,
    case when coalesce(e.note, '') = '' then 'not' end,
    case when not exists (select 1 from public.ia_records r where r.space_id = p_space and not r.deleted
                           and r.id = to_char(p_day, 'YYYY-MM-DD') || '/' || p_person || '/photo') then 'fotoğraf' end,
    case when not exists (select 1 from public.ia_records r where r.space_id = p_space and not r.deleted
                           and r.id = to_char(p_day, 'YYYY-MM-DD') || '/' || p_person || '/sketch') then 'çizim' end], null)
  from (select 1) one left join public.ia_entries e on e.space_id = p_space and e.person = p_person and e.day = p_day
$$;

-- How many days in a row both pages were finished, ending yesterday (today still counts if it is done).
create or replace function public.ia_streak(p_space uuid) returns int
language plpgsql stable set search_path = public, pg_temp as $$
declare d date := public.ia_today(); n int := 0;
begin
  if not (public.ia_page_done(p_space, 'self', d) and public.ia_page_done(p_space, 'partner', d)) then d := d - 1; end if;
  while n < 3660 and public.ia_page_done(p_space, 'self', d) and public.ia_page_done(p_space, 'partner', d) loop
    n := n + 1; d := d - 1;
  end loop;
  return n;
end $$;

-- The scheduler calls the 'remind' action three times a day; this decides by the hour (Istanbul) what goes out.
--   00:00  a new day has opened (everyone who wants reminders)
--   14:00  one small nudge for something the two of you have not touched lately (the year, the weekly goal, the jar, a message)
--   21:00  the page is not finished yet: which steps are left, and the streak at stake
create or replace function public.ia_remind_plan() returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare d date := public.ia_today(); h int := coalesce(nullif(current_setting('ia.test_hour', true), '')::int, extract(hour from now() at time zone 'Europe/Istanbul')::int);
        m record; body text; title text; tag text; targets jsonb; plans jsonb := '[]'::jsonb; fresh boolean;
        left_steps text[]; other text; streak int; j record; pct int; y int; md text;
        midnight text[] := array[
          'Yeni günün kilidi açıldı 🔓 Bugünün sorusu ve quizi hazır; aşkınızı bir adım öne taşıyın ♡',
          'Yeni bir gün, yeni bir sayfa ✨ Quizi çöz, serinizi büyütün 🔥',
          'Bugünün sayfası açıldı 💌 İlk adımı sen at, sevgilin peşinden gelsin ♡',
          'Gece yarısı sürprizi 🎁 Yeni soru, yeni quiz ve yeni bir çizim görevi sizi bekliyor',
          'Takvim yaprağı döndü 🌙 Bugün birbirinizi biraz daha tanıyın; quiz hazır ♡',
          'Yeni gün, yeni puanlar ⭐ Günün çift görevlerini tamamlayın, seviyeniz yükselsin'];
begin
  for m in select * from public.ia_members where remind loop
    other := case m.person when 'self' then 'partner' else 'self' end;
    body := null; tag := 'remind'; title := 'İkimize Ait';
    if h = 0 then
      insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.person, 'midnight', d) on conflict do nothing;
      get diagnostics fresh = row_count;
      continue when not fresh;
      streak := public.ia_streak(m.space_id);
      body := midnight[1 + (extract(doy from d)::int % array_length(midnight, 1))]
              || case when streak > 1 then ' · Seriniz ' || streak || ' gün 🔥' else '' end;
      title := 'Yeni gün açıldı 🔓'; tag := 'midnight';
    elsif h between 12 and 17 then
      insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.person, 'tip', d) on conflict do nothing;
      get diagnostics fresh = row_count;
      continue when not fresh;
      md := to_char(d, 'MM-DD');
      y := case when md <= '01-15' then extract(year from d)::int - 1 else extract(year from d)::int end;
      if (md >= '12-20' or md <= '01-10')
         and not exists (select 1 from public.ia_notified where space_id = m.space_id and person = m.person and kind = 'tipYear' || y) then
        body := y || ' yılınızın hikâyesi hazır ✨ Günleriniz, ruh hâlleriniz, kareleriniz… Birlikte izleyin';
        title := 'Yıl hikâyeniz ✨'; tag := 'tipYear';
        insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.person, 'tipYear' || y, d) on conflict do nothing;
      elsif extract(isodow from d) >= 4
         and not exists (select 1 from public.ia_records where space_id = m.space_id and not deleted
                           and id = 'plan/' || to_char(date_trunc('week', d)::date, 'YYYY-MM-DD') || '/g-' || m.person
                           and coalesce((data->>'done')::boolean, false)) then
        body := 'Bu haftanın çift görevi hâlâ bekliyor 🎯 Hafta bitmeden birlikte tamamlayın, +25 puan sizi bekliyor';
        title := 'Haftanın görevi 🎯'; tag := 'tipGoal';
      else
        select * into j from public.ia_jars where space_id = m.space_id and closed_at is null order by id desc limit 1;
        if found and j.done_at is null
           and not exists (select 1 from public.ia_jar_adds where jar_id = j.id and person = m.person and created_at > now() - interval '3 days')
           and not exists (select 1 from public.ia_notified where space_id = m.space_id and person = m.person and kind = 'tipJar' and day > d - 3) then
          pct := floor(100 * coalesce((select sum(amount) from public.ia_jar_adds where jar_id = j.id), 0) / j.target)::int;
          body := '“' || j.title || '” kumbarası %' || pct || ' doldu 🫙 Bugün küçük bir katkıya ne dersin?';
          title := 'Hayal kumbaranız 🫙'; tag := 'tipJar';
        elsif not found
           and not exists (select 1 from public.ia_notified where space_id = m.space_id and person = m.person and kind = 'tipJar' and day > d - 7) then
          body := 'Birlikte bir hayal kurun 🫙 Bir hedef koyun, ikiniz de ara ara kumbaraya bir şey atın';
          title := 'Hayal kumbarası 🫙'; tag := 'tipJar';
        elsif not exists (select 1 from public.ia_messages where space_id = m.space_id and person = m.person and created_at > now() - interval '20 hours') then
          body := 'Sevgiline bugün küçük bir mesaj gönder 💌 Tek dokunuşla hazır mesajlar da var';
          title := 'Aklında mı? 💌'; tag := 'tipMsg';
        end if;
        if tag = 'tipJar' then
          insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.person, 'tipJar', d) on conflict do nothing;
        end if;
      end if;
      continue when body is null;
    else
      continue when public.ia_page_done(m.space_id, m.person, d);
      insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.person, 'remind', d) on conflict do nothing;
      get diagnostics fresh = row_count;
      continue when not fresh;
      left_steps := public.ia_steps_left(m.space_id, m.person, d);
      streak := public.ia_streak(m.space_id);
      body := case when public.ia_page_done(m.space_id, other, d)
                   then 'Sevgilin sayfasını tamamladı ♡ Sende ' else 'Bugünün sayfasında ' end
              || coalesce(array_length(left_steps, 1), 0) || ' adım kaldı: ' || array_to_string(left_steps, ', ') || ' ⏳'
              || case when streak > 0 then ' Gün bitmeden tamamla, ' || streak || ' günlük seriniz yanmasın 🔥'
                      else ' Gün bitmeden tamamla ♡' end;
      title := 'Gün bitmeden ⏳';
    end if;
    insert into public.ia_inbox(user_id, kind, body) values (m.user_id, tag, body);
    select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
      into targets from public.ia_push where user_id = m.user_id;
    continue when jsonb_array_length(targets) = 0;
    plans := plans || jsonb_build_object('title', title, 'tag', tag, 'targets', targets, 'body', body);
  end loop;
  return plans;
end $$;
revoke all on function public.ia_remind_plan() from public, anon, authenticated;
grant execute on function public.ia_remind_plan() to service_role;

-- two more runs of the same 'remind' action: 00:00 and 14:07 Istanbul (21:00 and 11:07 UTC); 21:00 Istanbul already runs
do $do$ begin
  perform cron.schedule('ia-midnight', '0 21 * * *', (select command from cron.job where jobname = 'ia-remind'));
  perform cron.schedule('ia-tip', '7 11 * * *', (select command from cron.job where jobname = 'ia-remind'));
exception when others then raise notice 'cron yok: %', sqlerrm;
end $do$;

create or replace function public.ia_game_state(p_day text) returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; d date; mine public.ia_games; theirs public.ia_games;
begin
  m := public.ia_member();
  if coalesce(p_day, '') !~ '^\d{4}-\d{2}-\d{2}$' then raise exception 'Gün geçersiz.' using errcode = 'P0001'; end if;
  d := p_day::date;
  select * into mine from public.ia_games where space_id = m.space_id and day = d and person = m.person;
  select * into theirs from public.ia_games where space_id = m.space_id and day = d and person <> m.person;
  return jsonb_build_object(
    'day', to_char(d, 'YYYY-MM-DD'),
    'qset', coalesce(mine.qset, theirs.qset),
    'mine', case when mine.space_id is null then null else jsonb_build_object('picks', mine.picks, 'secs', mine.secs, 'score', mine.score) end,
    'theirs', case when theirs.space_id is null then null else jsonb_build_object('picks', theirs.picks, 'secs', theirs.secs, 'score', theirs.score) end);
end $$;
revoke all on function public.ia_game_state(text) from public, anon;
grant execute on function public.ia_game_state(text) to authenticated;



-- what the two phones need to run the game together; server clock included so both count down alike
create or replace function public.ia_game_live_state() returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; g public.ia_game_live; host_name text; other_name text; d date := public.ia_today();
begin
  m := public.ia_member();
  select * into g from public.ia_game_live where space_id = m.space_id;
  select nullif(btrim(name), '') into other_name from public.ia_members where space_id = m.space_id and person <> m.person;
  if g.space_id is null or g.day <> d then
    return jsonb_build_object('status', 'none', 'now', floor(extract(epoch from clock_timestamp()) * 1000), 'other_name', other_name,
      'seen', (select coalesce(jsonb_agg(qid), '[]'::jsonb) from public.ia_game_seen where space_id = m.space_id),
      'played', jsonb_build_object('mine', exists (select 1 from public.ia_games where space_id = m.space_id and day = d and person = m.person),
                                   'theirs', exists (select 1 from public.ia_games where space_id = m.space_id and day = d and person <> m.person)));
  end if;
  return jsonb_build_object(
    'status', case when g.status = 'waiting' and g.updated_at < now() - interval '15 minutes' then 'cancelled'
                   when g.status = 'started' and g.start_at < now() - interval '4 minutes' then 'over' else g.status end,
    'host', g.host, 'attempt', g.attempt, 'qset', g.qset, 'day', to_char(g.day, 'YYYY-MM-DD'),
    'start', case when g.start_at is null then null else floor(extract(epoch from g.start_at) * 1000) end,
    'picks', g.picks, 'cancelled_by', g.cancelled_by,
    'now', floor(extract(epoch from clock_timestamp()) * 1000), 'other_name', other_name,
    'seen', (select coalesce(jsonb_agg(qid), '[]'::jsonb) from public.ia_game_seen where space_id = m.space_id),
    'played', jsonb_build_object('mine', exists (select 1 from public.ia_games where space_id = m.space_id and day = d and person = m.person),
                                 'theirs', exists (select 1 from public.ia_games where space_id = m.space_id and day = d and person <> m.person)));
end $$;
revoke all on function public.ia_game_live_state() from public, anon;
grant execute on function public.ia_game_live_state() to authenticated;

create or replace function public.ia_game_open(p_qset text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; g public.ia_game_live; d date := public.ia_today();
begin
  m := public.ia_member();
  if coalesce(p_qset, '') !~ '^[ges][0-9]{1,4}(,[ges][0-9]{1,4}){9}$' then raise exception 'Sorular okunamadı.' using errcode = 'P0001'; end if;
  if exists (select 1 from public.ia_games where space_id = m.space_id and day = d) then
    raise exception 'Bugünün oyunu oynandı. Yarın yeni sorular gelecek ♡' using errcode = 'P0001';
  end if;
  select * into g from public.ia_game_live where space_id = m.space_id for update;
  -- the other one is already waiting: this is a join, not a new game
  if g.space_id is not null and g.day = d and g.status = 'waiting' and g.host <> m.person and g.updated_at > now() - interval '15 minutes' then
    return public.ia_game_live_state();
  end if;
  if g.space_id is not null and g.day = d and g.status = 'started' and g.start_at > now() - interval '4 minutes' then
    return public.ia_game_live_state();
  end if;
  insert into public.ia_game_live(space_id, day, host, status, attempt, qset, start_at, picks, cancelled_by, updated_at)
  values (m.space_id, d, m.person, 'waiting', 1, p_qset, null, '{}'::jsonb, null, now())
  on conflict (space_id) do update set day = excluded.day, host = excluded.host, status = 'waiting',
    attempt = case when public.ia_game_live.day = excluded.day then public.ia_game_live.attempt + 1 else 1 end,
    qset = excluded.qset, start_at = null, picks = '{}'::jsonb, cancelled_by = null, updated_at = now();
  return public.ia_game_live_state();
end $$;
revoke all on function public.ia_game_open(text) from public, anon;
grant execute on function public.ia_game_open(text) to authenticated;

create or replace function public.ia_game_ready() returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; g public.ia_game_live;
begin
  m := public.ia_member();
  select * into g from public.ia_game_live where space_id = m.space_id for update;
  if g.space_id is null or g.day <> public.ia_today() or g.status <> 'waiting' or g.updated_at < now() - interval '15 minutes' then
    raise exception 'Bu oyun artık bekliyor değil. Yeniden başlatabilirsin.' using errcode = 'P0001';
  end if;
  if g.host = m.person then raise exception 'Sevgilinin hazır olmasını bekliyoruz.' using errcode = 'P0001'; end if;
  update public.ia_game_live set status = 'started', start_at = now() + interval '4 seconds', updated_at = now() where space_id = m.space_id;
  insert into public.ia_game_seen(space_id, qid) select m.space_id, x from unnest(string_to_array(g.qset, ',')) x on conflict do nothing;
  return public.ia_game_live_state();
end $$;
revoke all on function public.ia_game_ready() from public, anon;
grant execute on function public.ia_game_ready() to authenticated;

create or replace function public.ia_game_cancel() returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  update public.ia_game_live set status = 'cancelled', cancelled_by = m.person, updated_at = now()
   where space_id = m.space_id and status in ('waiting', 'started');
  return public.ia_game_live_state();
end $$;
revoke all on function public.ia_game_cancel() from public, anon;
grant execute on function public.ia_game_cancel() to authenticated;

-- one answer: which question, which option ('-' when time ran out), how many seconds it took
create or replace function public.ia_game_pick(p_attempt int, p_i int, p_pick text, p_secs int) returns boolean
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; g public.ia_game_live; mine jsonb; other jsonb; marks jsonb;
begin
  m := public.ia_member();
  if p_i not between 0 and 9 or coalesce(p_pick, '') !~ '^[0-3-]$' or p_secs not between 0 and 10 then
    raise exception 'Cevap okunamadı.' using errcode = 'P0001';
  end if;
  select * into g from public.ia_game_live where space_id = m.space_id for update;
  if g.space_id is null or g.status <> 'started' or g.attempt <> p_attempt then return false; end if;
  mine := coalesce(g.picks -> m.person, jsonb_build_object('p', '----------', 's', '[0,0,0,0,0,0,0,0,0,0]'::jsonb));
  if substr(mine ->> 'p', p_i + 1, 1) <> '-' then return false; end if;
  mine := jsonb_build_object('p', overlay(mine ->> 'p' placing p_pick from p_i + 1 for 1), 's', jsonb_set(mine -> 's', array[p_i::text], to_jsonb(p_secs)));
  other := g.picks -> case m.person when 'self' then 'partner' else 'self' end;
  marks := coalesce(g.picks -> 'at', '[0,0,0,0,0,0,0,0,0,0]'::jsonb);
  -- both have answered: the question ends now for both, nobody waits for the clock
  if p_pick <> '-' and substr(coalesce(other ->> 'p', '----------'), p_i + 1, 1) <> '-' and (marks ->> p_i)::bigint = 0 then
    marks := jsonb_set(marks, array[p_i::text], to_jsonb(floor(extract(epoch from clock_timestamp()) * 1000)::bigint));
  end if;
  update public.ia_game_live set picks = jsonb_set(jsonb_set(picks, array[m.person], mine), '{at}', marks), updated_at = now() where space_id = m.space_id;
  return true;
end $$;
revoke all on function public.ia_game_pick(int, int, text, int) from public, anon;
grant execute on function public.ia_game_pick(int, int, text, int) to authenticated;

-- the end of a game together: both results are written by the server from the answers, once
create or replace function public.ia_game_finish(p_attempt int) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; g public.ia_game_live; who text; p text; secs jsonb; score int; i int; k text[]; t bigint; mk bigint;
begin
  m := public.ia_member();
  select * into g from public.ia_game_live where space_id = m.space_id for update;
  if g.space_id is null or g.status <> 'started' or g.attempt <> p_attempt then return public.ia_game_state(to_char(public.ia_today(), 'YYYY-MM-DD')); end if;
  t := floor(extract(epoch from g.start_at) * 1000)::bigint;
  for i in 0..9 loop
    mk := coalesce((g.picks -> 'at' ->> i)::bigint, 0);
    t := least(t + 10000, case when mk > 0 then mk else t + 10000 end) + 4000;
  end loop;
  if floor(extract(epoch from clock_timestamp()) * 1000) < t - 1500 then raise exception 'Oyun henüz bitmedi.' using errcode = 'P0001'; end if;
  k := string_to_array(g.qset, ',');
  foreach who in array array['self', 'partner'] loop
    p := coalesce(g.picks -> who ->> 'p', '----------');
    secs := coalesce(g.picks -> who -> 's', '[0,0,0,0,0,0,0,0,0,0]'::jsonb);
    score := 0;
    for i in 1..10 loop
      if left(k[i], 1) <> 's' and substr(p, i, 1) = '0' then
        score := score + 10 + least(5, ceil(greatest(0, 10 - coalesce((secs ->> (i - 1))::int, 10)) / 2.0)::int);
      end if;
    end loop;
    insert into public.ia_games(space_id, day, person, qset, picks, secs, score)
    values (m.space_id, g.day, who, g.qset, p, secs, score) on conflict do nothing;
  end loop;
  update public.ia_spaces set rev = rev + 1 where id = m.space_id;
  return public.ia_game_state(to_char(g.day, 'YYYY-MM-DD'));
end $$;
revoke all on function public.ia_game_finish(int) from public, anon;
grant execute on function public.ia_game_finish(int) to authenticated;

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
    when 'game' then 'Sevgilin günün oyununu oynadı 🎮 Bakalım onu geçebilecek misin?'
    when 'gameDone' then 'Günün oyunu bitti 🏆 Kazanan belli oldu, sonuçlara bak!'
    when 'gameInvite' then coalesce(nullif(btrim(m.name), ''), 'Sevgilin') || ' oyun başlattı 🎮 Katılmak için dokun'
  end;
  -- love:media:<id> — a photo or a voice note just put into the conversation (ia_message_put)
  parts := regexp_match(p_kind, '^love:(media|msg):([0-9]{1,18})$');
  if parts is not null then
    select * into msg from public.ia_messages where id = parts[2]::bigint and space_id = m.space_id and person = m.person
       and (kind = 'text') = (parts[1] = 'msg') and created_at > now() - interval '5 minutes';
    if found then
      tag := 'love'; media_msg := true;
      body := case msg.kind when 'photo' then '📷 Sana bir fotoğraf gönderdi' when 'voice' then '🎤 Sana sesli mesaj gönderdi' else msg.body end;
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
  elsif media_msg then
    once := 'msg:' || msg.id;
  elsif tag = 'love' then
    -- messages are a little chat now: one every ten seconds at most
    once := 'love:' || to_char(now() at time zone 'Europe/Istanbul', 'HH24:MI') || ':' || (floor(extract(second from now()))::int / 10);
  elsif p_kind = 'gameInvite' then
    once := p_kind || ':' || to_char(now() at time zone 'Europe/Istanbul', 'HH24:MI:SS');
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
                              when 'jar' then 'Hayal kumbaramız 🫙' when 'jarNew' then 'Yeni bir hayal 🫙' when 'jarDone' then 'Hayalimiz doldu 🎉' when 'game' then 'Günün oyunu 🎮' when 'gameDone' then 'Günün oyunu 🏆' when 'gameInvite' then 'Oyun daveti 🎮' else 'Sevgilinden ♡' end,
                            'body', body, 'tag', tag, 'targets', targets);
end $$;
