-- İkimize Ait · güncelleme 21
-- 1) dokunuşlar: tek dokunuşla sarıl / öp / aklımdasın / özledim
-- 2) Unutma beni: herkesin kendi listesi (beden, sevdikleri, istekleri) ve sevgilisi hakkında yalnız kendisinin gördüğü notlar
-- 3) anı haritası: birlikte gittiğiniz yerler, güne bağlı

create table if not exists public.ia_touches (
  id bigserial primary key,
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  person text not null check (person in ('self', 'partner')),
  kind text not null check (kind in ('hug', 'kiss', 'think', 'miss')),
  created_at timestamptz not null default now());
create index if not exists ia_touches_space on public.ia_touches(space_id, id);
alter table public.ia_touches enable row level security;
revoke all on public.ia_touches from public, anon, authenticated;

create table if not exists public.ia_about (
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  person text not null check (person in ('self', 'partner')),
  data jsonb not null default '{}'::jsonb,
  secret jsonb not null default '[]'::jsonb,
  updated_at timestamptz not null default now(),
  primary key (space_id, person));
alter table public.ia_about enable row level security;
revoke all on public.ia_about from public, anon, authenticated;

create table if not exists public.ia_places (
  id bigserial primary key,
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  person text not null check (person in ('self', 'partner')),
  day date not null,
  name text not null,
  lat double precision not null check (lat between -90 and 90),
  lng double precision not null check (lng between -180 and 180),
  note text not null default '',
  created_at timestamptz not null default now());
create index if not exists ia_places_space on public.ia_places(space_id, day);
alter table public.ia_places add column if not exists photos jsonb not null default '[]'::jsonb;
alter table public.ia_places enable row level security;
revoke all on public.ia_places from public, anon, authenticated;

-- ------------------------------------------------------------------ 1) touches
create or replace function public.ia_touch_send(p_kind text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; t public.ia_touches;
begin
  m := public.ia_member();
  if p_kind not in ('hug', 'kiss', 'think', 'miss') then raise exception 'Dokunuş okunamadı.' using errcode = 'P0001'; end if;
  if (select count(*) from public.ia_touches where space_id = m.space_id and person = m.person and created_at > now() - interval '1 minute') >= 20 then
    raise exception 'Biraz nefes al ♡ Bir dakika sonra yeniden gönderebilirsin.' using errcode = 'P0001';
  end if;
  insert into public.ia_touches(space_id, person, kind) values (m.space_id, m.person, p_kind) returning * into t;
  return jsonb_build_object('id', t.id);
end $$;
revoke all on function public.ia_touch_send(text) from public, anon;
grant execute on function public.ia_touch_send(text) to authenticated;

-- the other one's touches after a given id (newest last), with the sender's name
create or replace function public.ia_touch_new(p_after bigint default 0) returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  return jsonb_build_object(
    'name', (select nullif(btrim(name), '') from public.ia_members where space_id = m.space_id and person <> m.person),
    'last', (select coalesce(max(id), 0) from public.ia_touches where space_id = m.space_id and person <> m.person),
    'items', (select coalesce(jsonb_agg(jsonb_build_object('id', id, 'kind', kind, 'at', floor(extract(epoch from created_at) * 1000)) order by id), '[]'::jsonb)
                from (select * from public.ia_touches where space_id = m.space_id and person <> m.person and id > coalesce(p_after, 0)
                       order by id desc limit 20) z));
end $$;
revoke all on function public.ia_touch_new(bigint) from public, anon;
grant execute on function public.ia_touch_new(bigint) to authenticated;

-- ------------------------------------------------------------------ 2) Unutma beni
create or replace function public.ia_about_get() returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; mine public.ia_about; theirs public.ia_about;
begin
  m := public.ia_member();
  select * into mine from public.ia_about where space_id = m.space_id and person = m.person;
  select * into theirs from public.ia_about where space_id = m.space_id and person <> m.person;
  return jsonb_build_object(
    'mine', coalesce(mine.data, '{}'::jsonb),
    'notes', coalesce(mine.secret, '[]'::jsonb),
    'theirs', coalesce(theirs.data, '{}'::jsonb),
    'theirsAt', case when theirs.space_id is null then null else floor(extract(epoch from theirs.updated_at) * 1000) end,
    'name', (select nullif(btrim(name), '') from public.ia_members where space_id = m.space_id and person <> m.person));
end $$;
revoke all on function public.ia_about_get() from public, anon;
grant execute on function public.ia_about_get() to authenticated;

-- p_data: one's own list (the other one sees it); p_notes: notes about the other one (only oneself sees them)
create or replace function public.ia_about_set(p_data jsonb default null, p_notes jsonb default null) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  if p_data is not null and (jsonb_typeof(p_data) <> 'object' or octet_length(p_data::text) > 20000) then
    raise exception 'Liste çok uzun ya da okunamadı.' using errcode = 'P0001';
  end if;
  if p_notes is not null and (jsonb_typeof(p_notes) <> 'array' or octet_length(p_notes::text) > 20000 or jsonb_array_length(p_notes) > 100) then
    raise exception 'Notlar çok uzun ya da okunamadı.' using errcode = 'P0001';
  end if;
  insert into public.ia_about(space_id, person, data, secret) values (m.space_id, m.person, coalesce(p_data, '{}'::jsonb), coalesce(p_notes, '[]'::jsonb))
  on conflict (space_id, person) do update set
    data = coalesce(p_data, public.ia_about.data), secret = coalesce(p_notes, public.ia_about.secret),
    updated_at = case when p_data is not null then now() else public.ia_about.updated_at end;
  return public.ia_about_get();
end $$;
revoke all on function public.ia_about_set(jsonb, jsonb) from public, anon;
grant execute on function public.ia_about_set(jsonb, jsonb) to authenticated;

-- ------------------------------------------------------------------ 3) places
create or replace function public.ia_places() returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  return (select coalesce(jsonb_agg(jsonb_build_object('id', id, 'mine', person = m.person, 'day', to_char(day, 'YYYY-MM-DD'),
            'name', name, 'lat', lat, 'lng', lng, 'note', note, 'photos', photos) order by day desc, id desc), '[]'::jsonb)
          from public.ia_places where space_id = m.space_id);
end $$;
revoke all on function public.ia_places() from public, anon;
grant execute on function public.ia_places() to authenticated;

create or replace function public.ia_place_add(p_day text, p_name text, p_lat double precision, p_lng double precision, p_note text default '') returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; n text := btrim(coalesce(p_name, '')); d date;
begin
  m := public.ia_member();
  if coalesce(p_day, '') !~ '^\d{4}-\d{2}-\d{2}$' then raise exception 'Tarih okunamadı.' using errcode = 'P0001'; end if;
  d := p_day::date;
  if d > public.ia_today() + 1 or d < date '1990-01-01' then raise exception 'Tarih geçersiz.' using errcode = 'P0001'; end if;
  if char_length(n) not between 1 and 80 then raise exception 'Yerin adı 1–80 karakter olmalı.' using errcode = 'P0001'; end if;
  if p_lat is null or p_lng is null or p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'Konum okunamadı.' using errcode = 'P0001'; end if;
  if char_length(coalesce(p_note, '')) > 300 then raise exception 'Not en çok 300 karakter olabilir.' using errcode = 'P0001'; end if;
  if (select count(*) from public.ia_places where space_id = m.space_id) >= 2000 then raise exception 'Haritada çok fazla yer var.' using errcode = 'P0001'; end if;
  insert into public.ia_places(space_id, person, day, name, lat, lng, note) values (m.space_id, m.person, d, n, p_lat, p_lng, btrim(coalesce(p_note, '')));
  return public.ia_places();
end $$;
revoke all on function public.ia_place_add(text, text, double precision, double precision, text) from public, anon;
grant execute on function public.ia_place_add(text, text, double precision, double precision, text) to authenticated;

create or replace function public.ia_place_delete(p_id bigint) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  delete from public.ia_places where id = p_id and space_id = m.space_id and person = m.person;
  if not found then raise exception 'Yalnızca kendi eklediğin yeri silebilirsin.' using errcode = 'P0001'; end if;
  return public.ia_places();
end $$;
revoke all on function public.ia_place_delete(bigint) from public, anon;
grant execute on function public.ia_place_delete(bigint) to authenticated;

-- photos of a place: pictures in the journal's own storage folder, at most 8; either of you can add them
create or replace function public.ia_place_photos(p_id bigint, p_photos jsonb) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; x jsonb;
begin
  m := public.ia_member();
  if jsonb_typeof(p_photos) is distinct from 'array' or jsonb_array_length(p_photos) > 8 then
    raise exception 'Bir yere en çok 8 fotoğraf eklenebilir.' using errcode = 'P0001';
  end if;
  for x in select * from jsonb_array_elements(p_photos) loop
    if jsonb_typeof(x) <> 'string' or (x #>> '{}') !~ ('^' || m.space_id::text || '/[0-9a-f-]{36}\.(jpg|png|webp)$') then
      raise exception 'Fotoğraf okunamadı.' using errcode = 'P0001';
    end if;
  end loop;
  update public.ia_places set photos = p_photos where id = p_id and space_id = m.space_id;
  if not found then raise exception 'Bu yer bulunamadı.' using errcode = 'P0001'; end if;
  return public.ia_places();
end $$;
revoke all on function public.ia_place_photos(bigint, jsonb) from public, anon;
grant execute on function public.ia_place_photos(bigint, jsonb) to authenticated;

-- ------------------------------------------------------------------ the live screen and points know the new parts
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
      'tch', (select coalesce(max(id), 0) from public.ia_touches where space_id = m.space_id),
      'abt', (select coalesce(md5(string_agg(person || updated_at::text, ',' order by person)), '') from public.ia_about where space_id = m.space_id),
      'plc', (select count(*) || ':' || coalesce(max(id), 0) || ':' || md5(coalesce(string_agg(photos::text, ',' order by id), '')) from public.ia_places where space_id = m.space_id),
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
    places as (
      select day, person, least(count(*), 3) * 10 as xp from public.ia_places where space_id = s group by 1, 2),
    touches as (
      select (created_at at time zone 'Europe/Istanbul')::date as day, person, least(count(*), 5) as xp from public.ia_touches where space_id = s group by 1, 2),
    quests as (
      -- a day where both said good morning or good night, and a day where both wrote at least one message
      select day, 'both' as person, 20 as xp from public.ia_rituals where space_id = s group by day having count(distinct person) = 2
      union all
      select (created_at at time zone 'Europe/Istanbul')::date, 'both', 20 from public.ia_messages where space_id = s
       group by 1 having count(distinct person) = 2)
    select day, person, sum(xp)::int as xp from (
      select * from e union all select * from pic union all select * from pages union all select * from rit
      union all select * from msg union all select * from jar union all select * from plans union all select * from games union all select * from places union all select * from touches union all select * from quests) all_xp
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

-- the game: an answer can be changed until the question closes; when both have answered it closes 2 s later
create or replace function public.ia_game_pick(p_attempt int, p_i int, p_pick text, p_secs int) returns boolean
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; g public.ia_game_live; mine jsonb; other jsonb; marks jsonb; t bigint; mk bigint; qend bigint; nowms bigint; j int; cur text;
begin
  m := public.ia_member();
  if p_i not between 0 and 9 or coalesce(p_pick, '') !~ '^[0-3-]$' or p_secs not between 0 and 10 then
    raise exception 'Cevap okunamadı.' using errcode = 'P0001';
  end if;
  select * into g from public.ia_game_live where space_id = m.space_id for update;
  if g.space_id is null or g.status <> 'started' or g.attempt <> p_attempt then return false; end if;
  marks := coalesce(g.picks -> 'at', '[0,0,0,0,0,0,0,0,0,0]'::jsonb);
  nowms := floor(extract(epoch from clock_timestamp()) * 1000)::bigint;
  t := floor(extract(epoch from g.start_at) * 1000)::bigint;
  for j in 0..p_i - 1 loop
    mk := coalesce((marks ->> j)::bigint, 0);
    t := least(t + 10000, case when mk > 0 then mk else t + 10000 end) + 4000;
  end loop;
  mk := coalesce((marks ->> p_i)::bigint, 0);
  qend := case when mk > 0 then least(t + 10000, mk) else t + 10000 end;
  mine := coalesce(g.picks -> m.person, jsonb_build_object('p', '----------', 's', '[0,0,0,0,0,0,0,0,0,0]'::jsonb));
  cur := substr(mine ->> 'p', p_i + 1, 1);
  if p_pick = '-' then
    if cur <> '-' then return false; end if;        -- "no answer" never replaces an answer
  elsif nowms > qend + 250 or nowms < t - 1000 then
    return false;                                   -- the question is closed (or not open yet)
  end if;
  if cur = p_pick then return true; end if;
  mine := jsonb_build_object('p', overlay(mine ->> 'p' placing p_pick from p_i + 1 for 1), 's', jsonb_set(mine -> 's', array[p_i::text], to_jsonb(p_secs)));
  other := g.picks -> case m.person when 'self' then 'partner' else 'self' end;
  -- both have answered: the question closes 2 seconds later for both, so a last change is still possible
  if p_pick <> '-' and substr(coalesce(other ->> 'p', '----------'), p_i + 1, 1) <> '-' and mk = 0 then
    marks := jsonb_set(marks, array[p_i::text], to_jsonb(nowms + 2000));
  end if;
  update public.ia_game_live set picks = jsonb_set(jsonb_set(picks, array[m.person], mine), '{at}', marks), updated_at = now() where space_id = m.space_id;
  return true;
end $$;
revoke all on function public.ia_game_pick(int, int, text, int) from public, anon;
grant execute on function public.ia_game_pick(int, int, text, int) to authenticated;

-- ------------------------------------------------------------------ place photos: who added each, and delete your own
-- earlier photos were plain paths: they become {p, by}, "by" from who uploaded the file
update public.ia_places pl set photos = (
  select coalesce(jsonb_agg(case when jsonb_typeof(e) = 'string' then jsonb_build_object('p', e #>> '{}', 'by',
            coalesce((select mm.person from storage.objects o join public.ia_members mm on mm.user_id = o.owner
                       where o.bucket_id = 'ia-media' and o.name = e #>> '{}' and mm.space_id = pl.space_id limit 1), pl.person))
          else e end), '[]'::jsonb)
  from jsonb_array_elements(pl.photos) e)
where exists (select 1 from jsonb_array_elements(pl.photos) e where jsonb_typeof(e) = 'string');
drop function if exists public.ia_place_photos(bigint, jsonb);

create or replace function public.ia_places() returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  return (select coalesce(jsonb_agg(jsonb_build_object('id', id, 'mine', person = m.person, 'day', to_char(day, 'YYYY-MM-DD'),
            'name', name, 'lat', lat, 'lng', lng, 'note', note,
            'photos', (select coalesce(jsonb_agg(jsonb_build_object('p', e ->> 'p', 'mine', e ->> 'by' = m.person)), '[]'::jsonb)
                         from jsonb_array_elements(pl.photos) e)) order by day desc, id desc), '[]'::jsonb)
          from public.ia_places pl where space_id = m.space_id);
end $$;
revoke all on function public.ia_places() from public, anon;
grant execute on function public.ia_places() to authenticated;

create or replace function public.ia_place_photo_add(p_id bigint, p_paths jsonb) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; pl public.ia_places; x jsonb; add jsonb := '[]'::jsonb;
begin
  m := public.ia_member();
  select * into pl from public.ia_places where id = p_id and space_id = m.space_id for update;
  if not found then raise exception 'Bu yer bulunamadı.' using errcode = 'P0001'; end if;
  if jsonb_typeof(p_paths) is distinct from 'array' or jsonb_array_length(p_paths) = 0
     or jsonb_array_length(pl.photos) + jsonb_array_length(p_paths) > 8 then
    raise exception 'Bir yere en çok 8 fotoğraf eklenebilir.' using errcode = 'P0001';
  end if;
  for x in select * from jsonb_array_elements(p_paths) loop
    if jsonb_typeof(x) <> 'string' or (x #>> '{}') !~ ('^' || m.space_id::text || '/[0-9a-f-]{36}\.(jpg|png|webp)$') then
      raise exception 'Fotoğraf okunamadı.' using errcode = 'P0001';
    end if;
    add := add || jsonb_build_array(jsonb_build_object('p', x #>> '{}', 'by', m.person));
  end loop;
  update public.ia_places set photos = photos || add where id = p_id;
  return public.ia_places();
end $$;
revoke all on function public.ia_place_photo_add(bigint, jsonb) from public, anon;
grant execute on function public.ia_place_photo_add(bigint, jsonb) to authenticated;

create or replace function public.ia_place_photo_delete(p_id bigint, p_path text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; pl public.ia_places;
begin
  m := public.ia_member();
  select * into pl from public.ia_places where id = p_id and space_id = m.space_id for update;
  if not found then raise exception 'Bu yer bulunamadı.' using errcode = 'P0001'; end if;
  if not exists (select 1 from jsonb_array_elements(pl.photos) e where e ->> 'p' = p_path and e ->> 'by' = m.person) then
    raise exception 'Yalnızca kendi eklediğin fotoğrafı silebilirsin.' using errcode = 'P0001';
  end if;
  update public.ia_places set photos = (select coalesce(jsonb_agg(e), '[]'::jsonb) from jsonb_array_elements(pl.photos) e where e ->> 'p' <> p_path)
   where id = p_id;
  return public.ia_places();   -- the file itself goes with the nightly sweep
end $$;
revoke all on function public.ia_place_photo_delete(bigint, text) from public, anon;
grant execute on function public.ia_place_photo_delete(bigint, text) to authenticated;

-- the nightly sweep keeps files that a place on the map still shows
create or replace function public.ia_store_orphans() returns jsonb
language sql stable security definer set search_path = public, pg_temp as $$
  select coalesce(jsonb_agg(name), '[]'::jsonb) from (
    select o.name from storage.objects o
     where o.bucket_id = 'ia-media' and o.created_at < now() - interval '2 hours'
       and not exists (select 1 from public.ia_records r where r.path = o.name and not r.deleted)
       and not exists (select 1 from public.ia_places pl, jsonb_array_elements(pl.photos) e
                        where pl.space_id::text = split_part(o.name, '/', 1) and coalesce(e ->> 'p', e #>> '{}') = o.name)
     order by o.created_at limit 500) x
$$;
revoke all on function public.ia_store_orphans() from public, anon, authenticated;
grant execute on function public.ia_store_orphans() to service_role;

-- ------------------------------------------------------------------ voice notes: any audio type the phone records
create or replace function public.ia_message_put(p_kind text, p_media text, p_caption text default '') returns bigint
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; t text := btrim(regexp_replace(coalesce(p_caption, ''), '\s+', ' ', 'g')); new_id bigint;
begin
  m := public.ia_member();
  if p_kind = 'photo' then
    if p_media is null or char_length(p_media) > 1600000 or p_media !~ '^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/]+={0,2}$' then
      raise exception 'Fotoğraf gönderilemedi.' using errcode = 'P0001';
    end if;
  elsif p_kind = 'voice' then
    -- Safari labels recorded sound as video/mp4: it is the same file
    p_media := regexp_replace(coalesce(p_media, ''), '^data:video/(mp4|webm)', 'data:audio/\1');
    if p_media = '' or p_media !~ '^data:audio/[a-z0-9.+-]{2,20}(;[^;,]{1,100})*;base64,[A-Za-z0-9+/]+={0,2}$' then
      raise exception 'Sesli mesaj okunamadı. Tekrar kaydetmeyi dene.' using errcode = 'P0001';
    end if;
    if char_length(p_media) > 4000000 then
      raise exception 'Sesli mesaj çok uzun. Biraz daha kısa bir kayıt dene.' using errcode = 'P0001';
    end if;
  else
    raise exception 'Geçersiz mesaj.' using errcode = 'P0001';
  end if;
  if char_length(t) > 200 then t := left(t, 200); end if;
  if exists (select 1 from public.ia_messages where space_id = m.space_id and person = m.person and kind <> 'text'
              and created_at > now() - interval '4 seconds') then
    raise exception 'Biraz yavaş ♡ Birkaç saniye sonra tekrar dene.' using errcode = 'P0001';
  end if;
  insert into public.ia_messages(space_id, person, body, kind, media)
  values (m.space_id, m.person, coalesce(nullif(t, ''), case p_kind when 'photo' then '📷 Fotoğraf' else '🎤 Sesli mesaj' end), p_kind, p_media)
  returning id into new_id;
  return new_id;
end $$;
revoke all on function public.ia_message_put(text, text, text) from public, anon;
grant execute on function public.ia_message_put(text, text, text) to authenticated;
