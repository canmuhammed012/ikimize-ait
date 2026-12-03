-- İkimize Ait · shared journal backend (accounts + invite code)
-- Every table is closed to the API (row level security on, no policies, no grants).
-- The page talks only to the ia_* functions below. Each one works out who is
-- calling from the signed-in account (auth.uid()) and which journal that account
-- belongs to; nothing is readable or writable outside the caller's own journal.

-- leftovers of the first, link-key based version
drop function if exists public.ia_journal(text);
drop function if exists public.ia_save(text, text, text, text);
drop function if exists public.ia_pull(text, bigint);
drop function if exists public.ia_blob(text, text);
drop function if exists public.ia_put(text, jsonb, text, boolean);
drop function if exists public.ia_delete(text, text);
drop function if exists public.ia_member(text);
do $$ begin
  if exists (select 1 from information_schema.columns
              where table_schema = 'public' and table_name = 'ia_members' and column_name = 'token_hash') then
    drop table public.ia_members;
    delete from public.ia_spaces;  -- link-key journals had no accounts behind them
  end if;
end $$;

create table if not exists public.ia_spaces(
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  rev bigint not null default 0
);
alter table public.ia_spaces add column if not exists invite_code text unique;

create table if not exists public.ia_members(
  user_id uuid primary key references auth.users(id) on delete cascade,
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  person text not null check (person in ('self','partner')),
  created_at timestamptz not null default now(),
  unique (space_id, person)
);

create table if not exists public.ia_entries(
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  day date not null,
  person text not null check (person in ('self','partner')),
  mood text not null default '',
  answer text not null default '',
  note text not null default '',
  choice text not null default '',
  updated_at timestamptz not null default now(),
  primary key (space_id, day, person)
);

create table if not exists public.ia_records(
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  id text not null,
  kind text not null,
  person text not null,
  data jsonb not null default '{}'::jsonb,
  blob text,
  blob_rev bigint,
  rev bigint not null,
  deleted boolean not null default false,
  updated_at timestamptz not null default now(),
  primary key (space_id, id)
);
create index if not exists ia_records_rev on public.ia_records(space_id, rev);
alter table public.ia_entries add column if not exists song text not null default '';
alter table public.ia_members add column if not exists remind boolean not null default true;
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
-- what each of them tells about themselves
alter table public.ia_members add column if not exists name text not null default '';
alter table public.ia_members add column if not exists birthday date;
-- the day the two of them count from
alter table public.ia_spaces add column if not exists since date;
-- a picture kept in file storage (bucket ia-media) instead of inside the row
alter table public.ia_records add column if not exists path text;
create unique index if not exists ia_records_path on public.ia_records(path) where path is not null;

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

alter table public.ia_spaces enable row level security;
alter table public.ia_members enable row level security;
alter table public.ia_entries enable row level security;
alter table public.ia_records enable row level security;
revoke all on public.ia_spaces, public.ia_members, public.ia_entries, public.ia_records from anon, authenticated;

-- The shared day follows Istanbul time, as the page always has.
create or replace function public.ia_today() returns date
language sql stable set search_path = public, pg_temp as $$
  select (now() at time zone 'Europe/Istanbul')::date
$$;

-- The caller's membership. Raises when signed out or not in a journal yet.
create or replace function public.ia_member() returns public.ia_members
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; uid uuid := auth.uid();
begin
  if uid is null then
    raise exception 'Giriş yapman gerekiyor.' using errcode = 'P0001';
  end if;
  select * into m from public.ia_members where user_id = uid;
  if not found then
    raise exception 'Henüz bir günlüğe bağlı değilsin.' using errcode = 'P0001';
  end if;
  return m;
end $$;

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
                            'since', to_char(s.since, 'YYYY-MM-DD'), 'space', m.space_id,
                            'name', m.name, 'birthday', to_char(m.birthday, 'YYYY-MM-DD'),
                            'partner', (select jsonb_build_object('name', o.name, 'birthday', to_char(o.birthday, 'YYYY-MM-DD'))
                                          from public.ia_members o where o.space_id = m.space_id and o.user_id <> m.user_id),
                            'invite', case when m.person = 'self' and not paired then s.invite_code end);
end $$;

-- Start a journal. The caller becomes Tilki and gets a one-time invite code.
create or replace function public.ia_create() returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare uid uuid := auth.uid(); sid uuid; code text;
begin
  if uid is null then
    raise exception 'Giriş yapman gerekiyor.' using errcode = 'P0001';
  end if;
  if exists (select 1 from public.ia_members where user_id = uid) then
    return public.ia_status();
  end if;
  if (select count(*) from public.ia_spaces) >= 50 then
    raise exception 'Şu an yeni günlük açılamıyor.' using errcode = 'P0001';
  end if;
  code := upper(substr(replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', ''), 1, 12));
  insert into public.ia_spaces(invite_code) values (code) returning id into sid;
  insert into public.ia_members(user_id, space_id, person) values (uid, sid, 'self');
  return public.ia_status();
end $$;

-- Join a journal with its invite code. The caller becomes Tavşan; the code is spent.
create or replace function public.ia_join(p_code text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare uid uuid := auth.uid(); sid uuid; code text := upper(regexp_replace(coalesce(p_code, ''), '[^A-Za-z0-9]', '', 'g'));
begin
  if uid is null then
    raise exception 'Giriş yapman gerekiyor.' using errcode = 'P0001';
  end if;
  if exists (select 1 from public.ia_members where user_id = uid) then
    raise exception 'Zaten bir günlüğe bağlısın.' using errcode = 'P0001';
  end if;
  if char_length(code) <> 12 then
    raise exception 'Davet kodu geçersiz ya da kullanılmış.' using errcode = 'P0001';
  end if;
  select id into sid from public.ia_spaces where invite_code = code for update;
  if not found or exists (select 1 from public.ia_members where space_id = sid and person = 'partner') then
    raise exception 'Davet kodu geçersiz ya da kullanılmış.' using errcode = 'P0001';
  end if;
  insert into public.ia_members(user_id, space_id, person) values (uid, sid, 'partner');
  update public.ia_spaces set invite_code = null where id = sid;
  return public.ia_status();
end $$;

-- What one member is allowed to see of a record. A capsule written by the
-- other person stays sealed (no note, no photo) until its release day.
create or replace function public.ia_view(rec public.ia_records, me text, d date) returns jsonb
language sql stable set search_path = public, pg_temp as $$
  select case
    when rec.deleted then
      jsonb_build_object('id', rec.id, 'rev', rec.rev, 'deleted', true)
    when rec.kind = 'capsule' and rec.person <> me and (rec.data->>'release') > to_char(d, 'YYYY-MM-DD') then
      jsonb_build_object('id', rec.id, 'rev', rec.rev, 'deleted', false, 'hasBlob', false, 'blobRev', null,
                         'data', (rec.data - 'note') || jsonb_build_object('sealed', true))
    else
      jsonb_build_object('id', rec.id, 'rev', rec.rev, 'deleted', false, 'hasBlob', rec.blob is not null or rec.path is not null,
                         'blobRev', rec.blob_rev, 'data', rec.data)
  end
$$;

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
           -- from 3 December 2026 everything the other one wrote that day is a surprise:
           -- it opens only once you have finished your own page for that day too
           'mood', case when e.person = m.person or e.day < date '2026-12-03' or done.ok then e.mood else '' end,
           'note', case when e.person = m.person or e.day < date '2026-12-03' or done.ok then e.note else '' end,
           'song', case when e.person = m.person or e.day < date '2026-12-03' or done.ok then e.song else '' end,
           'hasMood', e.mood <> '',
           'hasNote', e.note <> '',
           'hasSong', e.song <> '',
           'hasAnswer', e.answer <> '',
           -- before that: the other person's answer unlocks once you have answered that day
           'answer', case when e.person = m.person or (e.day < date '2026-12-03' and coalesce(mine.answer, '') <> '') or done.ok then e.answer else '' end,
           'hasQuiz', e.choice ~ '^[0-3]{3,4}$',
           'legacyQuiz', e.choice ~ '^[0-3]{3}$',
           -- the quiz is its own little game: the answers open as soon as you have played it too
           'choice', case when e.person = m.person or coalesce(mine.choice, '') ~ '^[0-3]{3,4}$' then e.choice else '' end
         ) order by e.day desc, e.person), '[]'::jsonb)
    into result
    from public.ia_entries e
    left join public.ia_entries mine
      on mine.space_id = e.space_id and mine.day = e.day and mine.person = m.person
    cross join lateral (select e.person <> m.person and e.day >= date '2026-12-03'
                               and public.ia_page_done(m.space_id, m.person, e.day) as ok) done
   where e.space_id = m.space_id;
  return jsonb_build_object('today', to_char(public.ia_today(), 'YYYY-MM-DD'), 'person', m.person, 'rows', result,
    'days', plans, 'bank', coalesce((select (value->>'rev')::integer from public.ia_config where key = 'bank'), 0),
    'since', (select to_char(since, 'YYYY-MM-DD') from public.ia_spaces where id = m.space_id),
    'unread', (select count(*) from public.ia_inbox where user_id = m.user_id and read_at is null));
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
    if char_length(v) > 1200 then raise exception 'Cevap çok uzun.' using errcode = 'P0001'; end if;
  elsif p_field = 'note' then
    if char_length(v) > 600 then raise exception 'Not çok uzun.' using errcode = 'P0001'; end if;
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

create or replace function public.ia_pull(p_since bigint default 0) returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; d date := public.ia_today(); r bigint; recs jsonb;
begin
  m := public.ia_member();
  select rev into r from public.ia_spaces where id = m.space_id;
  select coalesce(jsonb_agg(public.ia_view(rec, m.person, d) order by rec.rev), '[]'::jsonb)
    into recs
    from public.ia_records rec
   where rec.space_id = m.space_id and rec.rev > coalesce(p_since, 0);
  return jsonb_build_object('rev', r, 'person', m.person, 'records', recs);
end $$;

create or replace function public.ia_blob(p_id text) returns text
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; d date := public.ia_today(); rec public.ia_records;
begin
  m := public.ia_member();
  select * into rec from public.ia_records where space_id = m.space_id and id = p_id and not deleted;
  if not found then return null; end if;
  if rec.kind = 'capsule' and rec.person <> m.person and (rec.data->>'release') > to_char(d, 'YYYY-MM-DD') then
    return null;
  end if;
  -- either the picture itself (older rows) or where it is kept in file storage
  return coalesce('store:' || rec.path, rec.blob);
end $$;

create or replace function public.ia_put(p_record jsonb, p_blob text default null, p_keep boolean default false) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare
  m public.ia_members;
  d date := public.ia_today();
  today_s text := to_char(public.ia_today(), 'YYYY-MM-DD');
  v_id text; v_kind text; v_person text; v_day text;
  clean jsonb;
  old public.ia_records;
  has_old boolean;
  r bigint;
  n_records bigint; n_bytes bigint;
  v_path text; has_new boolean;
begin
  m := public.ia_member();
  if p_record is null or jsonb_typeof(p_record) <> 'object' then
    raise exception 'Geçersiz kayıt.' using errcode = 'P0001';
  end if;
  v_id := p_record->>'id'; v_kind := p_record->>'kind'; v_person := coalesce(p_record->>'person', ''); v_day := p_record->>'day';
  if v_id is null or char_length(v_id) not between 1 and 110
     or v_kind is null or v_kind not in ('photo', 'sketch', 'capsule', 'relay', 'star', 'plan', 'react')
     or v_person not in ('self', 'partner', '')
     or v_day is null or v_day !~ '^\d{4}-\d{2}-\d{2}$' then
    raise exception 'Geçersiz kayıt.' using errcode = 'P0001';
  end if;
  if octet_length(p_record::text) > 4000000 then
    raise exception 'Kayıt çok büyük.' using errcode = 'P0001';
  end if;
  if p_blob like 'store:%' then
    -- the picture was uploaded to file storage first; the record only points at it
    v_path := substr(p_blob, 7);
    p_blob := null;
    if not public.ia_store_free(m.space_id, v_path, v_id) then
      raise exception 'Geçersiz fotoğraf.' using errcode = 'P0001';
    end if;
  elsif p_blob is not null and (char_length(p_blob) > 8000000 or p_blob !~ '^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/]+={0,2}$') then
    raise exception 'Geçersiz fotoğraf.' using errcode = 'P0001';
  end if;
  if v_kind = 'react' then
    -- a reaction is one emoji, left by the one who sends it, on something the partner shared
    if v_person <> m.person or p_blob is not null or v_path is not null
       -- any single emoji (no plain letters or digits)
       or char_length(coalesce(p_record->>'emoji', '')) not between 1 and 12 or p_record->>'emoji' ~ '[\x00-\x7F]'
       or coalesce(p_record->>'type', '') not in ('answer', 'note', 'photo', 'sketch', 'song')
       or coalesce(p_record->>'owner', '') not in ('self', 'partner') or p_record->>'owner' = m.person
       or v_id <> 'react/' || v_day || '/' || (p_record->>'owner') || '/' || (p_record->>'type') then
      raise exception 'Geçersiz tepki.' using errcode = 'P0001';
    end if;
  end if;
  has_new := p_blob is not null or v_path is not null;
  clean := p_record - 'blob' - 'sealed' - 'blobRev';

  select * into old from public.ia_records where space_id = m.space_id and id = v_id for update;
  has_old := found and not old.deleted;

  if has_old and p_keep then
    return jsonb_build_object('stored', false, 'record', public.ia_view(old, m.person, d));
  end if;

  if not has_old then
    -- one journal cannot fill the whole (free) database
    select count(*), coalesce(sum(octet_length(blob)), 0) into n_records, n_bytes
      from public.ia_records where space_id = m.space_id and not deleted;
    if n_records >= 20000 or n_bytes + coalesce(octet_length(p_blob), 0) > 300000000 then
      raise exception 'Günlüğün alanı doldu. Eski karelerden silip tekrar dene.' using errcode = 'P0001';
    end if;
  end if;

  if has_old and old.kind = 'capsule' and old.person <> m.person then
    -- the receiver can do exactly one thing to a capsule: open it once it is due
    if (old.data->>'release') > today_s then
      raise exception 'Bu zarf henüz açılamaz.' using errcode = 'P0001';
    end if;
    clean := old.data || jsonb_build_object('opened', true);
    v_kind := old.kind; v_person := old.person;
    p_blob := null; v_path := null; has_new := false;
  elsif v_kind = 'capsule' then
    if v_person <> m.person then
      raise exception 'Geçersiz kayıt.' using errcode = 'P0001';
    end if;
    if has_old then
      -- the sender cannot un-open or re-date a capsule that is already sealed
      clean := clean || jsonb_build_object('release', old.data->'release', 'opened', coalesce(old.data->'opened', 'false'::jsonb));
    elsif coalesce(clean->>'release', '') !~ '^\d{4}-\d{2}-\d{2}$' or (clean->>'release') <= today_s then
      raise exception 'Zarf en erken yarın açılabilir.' using errcode = 'P0001';
    end if;
  end if;

  update public.ia_spaces set rev = rev + 1 where id = m.space_id returning rev into r;
  insert into public.ia_records as t (space_id, id, kind, person, data, blob, path, blob_rev, rev, deleted, updated_at)
  values (m.space_id, v_id, v_kind, v_person, clean, p_blob, v_path, case when has_new then r end, r, false, now())
  on conflict (space_id, id) do update set
    kind = excluded.kind,
    person = excluded.person,
    data = excluded.data,
    blob = case when has_new then excluded.blob when t.deleted then null else t.blob end,
    path = case when has_new then excluded.path when t.deleted then null else t.path end,
    blob_rev = case when has_new then excluded.blob_rev when t.deleted then null else t.blob_rev end,
    rev = excluded.rev,
    deleted = false,
    updated_at = now()
  returning * into old;
  return jsonb_build_object('stored', true, 'record', public.ia_view(old, m.person, d));
end $$;

create or replace function public.ia_delete(p_id text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; old public.ia_records; r bigint;
begin
  m := public.ia_member();
  select * into old from public.ia_records where space_id = m.space_id and id = p_id for update;
  if not found or old.deleted then
    select rev into r from public.ia_spaces where id = m.space_id;
    return jsonb_build_object('rev', r, 'deleted', false);
  end if;
  if old.kind = 'capsule' and old.person <> m.person then
    raise exception 'Bu zarfı yalnızca gönderen silebilir.' using errcode = 'P0001';
  end if;
  update public.ia_spaces set rev = rev + 1 where id = m.space_id returning rev into r;
  update public.ia_records
     set deleted = true, data = '{}'::jsonb, blob = null, path = null, blob_rev = null, rev = r, updated_at = now()
   where space_id = m.space_id and id = p_id;
  return jsonb_build_object('rev', r, 'deleted', true);
end $$;

-- ---------------------------------------------------------------- notifications
-- Each device that turned notifications on has one row here. The keys are the
-- public half the browser hands out for exactly this purpose.
create table if not exists public.ia_push(
  endpoint text primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  p256dh text not null,
  auth text not null,
  created_at timestamptz not null default now()
);
-- Server-only settings: the signing key pair the notification sender made for itself.
create table if not exists public.ia_config(
  key text primary key,
  value jsonb not null
);
-- One notification of each kind per person per day, so nobody gets nagged.
create table if not exists public.ia_notified(
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  person text not null,
  kind text not null,
  day date not null,
  primary key (space_id, person, kind, day)
);
alter table public.ia_push enable row level security;
alter table public.ia_config enable row level security;
alter table public.ia_notified enable row level security;
revoke all on public.ia_push, public.ia_config, public.ia_notified from anon, authenticated;

create or replace function public.ia_push_save(p_endpoint text, p_p256dh text, p_auth text) returns boolean
language plpgsql security definer set search_path = public, pg_temp as $$
declare uid uuid := auth.uid();
begin
  if uid is null then
    raise exception 'Giriş yapman gerekiyor.' using errcode = 'P0001';
  end if;
  if p_endpoint is null or char_length(p_endpoint) not between 20 and 1000 or p_endpoint !~ '^https://[^\s]+$'
     or p_p256dh is null or p_p256dh !~ '^[A-Za-z0-9_-]{80,100}=*$'
     or p_auth is null or p_auth !~ '^[A-Za-z0-9_-]{16,40}=*$' then
    raise exception 'Bildirim kaydı geçersiz.' using errcode = 'P0001';
  end if;
  insert into public.ia_push(endpoint, user_id, p256dh, auth) values (p_endpoint, uid, p_p256dh, p_auth)
  on conflict (endpoint) do update set user_id = excluded.user_id, p256dh = excluded.p256dh, auth = excluded.auth, created_at = now();
  -- keep the ten most recent devices of an account
  delete from public.ia_push where user_id = uid and endpoint not in
    (select endpoint from public.ia_push where user_id = uid order by created_at desc limit 10);
  return true;
end $$;

create or replace function public.ia_push_remove(p_endpoint text) returns boolean
language plpgsql security definer set search_path = public, pg_temp as $$
declare uid uuid := auth.uid();
begin
  if uid is null then
    raise exception 'Giriş yapman gerekiyor.' using errcode = 'P0001';
  end if;
  delete from public.ia_push where endpoint = p_endpoint and user_id = uid;
  return found;
end $$;

-- The sender's key pair: stored once, returned ever after. Server only.
create or replace function public.ia_vapid(p_public text default null, p_private jsonb default null) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare v jsonb;
begin
  if p_public is not null and p_private is not null then
    insert into public.ia_config(key, value) values ('vapid', jsonb_build_object('public', p_public, 'private', p_private))
    on conflict (key) do nothing;
  end if;
  select value into v from public.ia_config where key = 'vapid';
  return v;
end $$;

-- Who should hear about what p_user just did, and in which words. Server only.
create or replace function public.ia_push_plan(p_user uuid, p_kind text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; other uuid; body text; targets jsonb; fresh boolean; tag text := p_kind; parts text[]; once text := p_kind;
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
  end;
  -- love:<n> — one of the ready little messages, sent at a tap (one per half hour)
  if p_kind ~ '^love:([1-9]|10)$' then
    tag := 'love';
    body := (array['Seni çok seviyorum ❤️','Seni çok özlüyorum 🥺','Aklımdasın ♡','Sana sarılmak istiyorum 🤗','Sana bir öpücük gönderdim 😘',
                                  'Seni düşünüyorum 💭','Seninle gurur duyuyorum ✨','Günaydın sevgilim ☀️','İyi geceler sevgilim 🌙','Her şey yolunda mı? Buradayım 🫶'])[substr(p_kind, 6)::int];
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
  parts := regexp_match(p_kind, '^react:(answer|note|photo|sketch|song):([^:]{1,16}):(\d{4}-\d{2}-\d{2})$');
  if parts is not null and char_length(parts[2]) between 1 and 12 and parts[2] !~ '[\x00-\x7F]' then
    tag := 'react';
    body := 'Sevgilin ' || case parts[1] when 'answer' then 'cevabına' when 'note' then 'notuna' when 'photo' then 'fotoğrafına'
                                       when 'sketch' then 'çizimine' else 'şarkına' end || ' ' || parts[2] || ' bıraktı';
  end if;
  if body is null then return jsonb_build_object('send', false, 'why', 'unknown-kind'); end if;
  select user_id into other from public.ia_members where space_id = m.space_id and user_id <> p_user;
  if not found then return jsonb_build_object('send', false, 'why', 'alone'); end if;
  -- a note or an envelope rings every time (one per ten minutes, so fixing a typo stays quiet); a nudge once an hour
  if p_kind in ('note', 'capsule') then
    once := p_kind || ':' || to_char(now() at time zone 'Europe/Istanbul', 'HH24') || ':' || (extract(minute from now())::int / 10);
  elsif tag = 'love' then
    once := 'love:' || to_char(now() at time zone 'Europe/Istanbul', 'HH24') || ':' || (extract(minute from now())::int / 30);
  elsif p_kind = 'nudge' then
    once := p_kind || ':' || to_char(now() at time zone 'Europe/Istanbul', 'HH24');
  end if;
  insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.person, once, public.ia_today())
  on conflict do nothing;
  get diagnostics fresh = row_count;
  if not fresh then return jsonb_build_object('send', false, 'why', 'already-today'); end if;
  insert into public.ia_inbox(user_id, kind, body) values (other, tag, body);
  select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
    into targets from public.ia_push where user_id = other;
  return jsonb_build_object('send', jsonb_array_length(targets) > 0, 'why', case when jsonb_array_length(targets) > 0 then 'ok' else 'no-device' end,
                            'title', case tag when 'flow' then 'Sayfası tamam ✨' when 'note' then 'Yeni bir not 💌' when 'capsule' then 'Zaman kapsülü ✉'
                              when 'relay' then 'Ortak çizim ✎' when 'relayDone' then 'Ortak çizim ✎' when 'song' then 'Günün şarkısı ♪'
                              when 'nudge' then 'Seni bekliyor 🫶' when 'react' then 'Yeni bir tepki 💞' when 'quiz' then 'Bugünün quizi 🎯'
                              when 'love' then 'Sevgilinden 💌' else 'Sevgilinden ♡' end,
                            'body', body, 'tag', tag, 'targets', targets);
end $$;

create or replace function public.ia_push_drop(p_endpoint text) returns boolean
language sql security definer set search_path = public, pg_temp as $$
  delete from public.ia_push where endpoint = p_endpoint returning true
$$;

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
      'body', case when partner_done then 'Sevgilin bugünün sayfasını tamamladı; seninki seni bekliyor ♡'
                   else 'Bugünün sayfası seni bekliyor ♡' end);
  end loop;
  return plans;
end $$;

-- The evening round is started by the database's own scheduler, which proves
-- itself with a secret that is generated here and never leaves the server.
insert into public.ia_config(key, value)
values ('cron', jsonb_build_object('secret', replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '')))
on conflict (key) do nothing;
create or replace function public.ia_cron_ok(p_secret text) returns boolean
language sql stable security definer set search_path = public, pg_temp as $$
  select coalesce((select value->>'secret' = p_secret from public.ia_config where key = 'cron'), false)
$$;

revoke all on function public.ia_set_remind(boolean) from public, anon;
grant execute on function public.ia_set_remind(boolean) to authenticated;
revoke all on function public.ia_page_done(uuid, text, date) from public, anon, authenticated;
revoke all on function public.ia_remind_plan() from public, anon, authenticated;
revoke all on function public.ia_cron_ok(text) from public, anon, authenticated;
grant execute on function public.ia_remind_plan() to service_role;
grant execute on function public.ia_cron_ok(text) to service_role;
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

revoke all on function public.ia_pick(uuid, text) from public, anon, authenticated;
revoke all on function public.ia_plan_day(uuid, date) from public, anon, authenticated;
revoke all on function public.ia_bank_apply(jsonb) from public, anon, authenticated;
revoke all on function public.ia_bank_sync() from public, anon, authenticated;
revoke all on function public.ia_bank_get() from public, anon;
grant execute on function public.ia_bank_get() to authenticated;
-- ---------------------------------------------------------------- the day they count from
create or replace function public.ia_set_since(p_day text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; d date;
begin
  m := public.ia_member();
  if coalesce(p_day, '') = '' then
    update public.ia_spaces set since = null where id = m.space_id;
    return public.ia_status();
  end if;
  if p_day !~ '^\d{4}-\d{2}-\d{2}$' then
    raise exception 'Geçersiz tarih.' using errcode = 'P0001';
  end if;
  begin
    d := p_day::date;
  exception when others then
    raise exception 'Geçersiz tarih.' using errcode = 'P0001';
  end;
  if d > public.ia_today() then
    raise exception 'Başlangıç günü bugünden ileri olamaz.' using errcode = 'P0001';
  end if;
  if d < date '1950-01-01' then
    raise exception 'Geçersiz tarih.' using errcode = 'P0001';
  end if;
  update public.ia_spaces set since = d where id = m.space_id;
  return public.ia_status();
end $$;

-- The next time a yearly day comes round, counted from d (29 February → 28 February in short years).
create or replace function public.ia_next_day(p date, d date) returns date
language sql immutable set search_path = public, pg_temp as $$
  select case when (p + make_interval(years => extract(year from d)::integer - extract(year from p)::integer))::date >= d
              then (p + make_interval(years => extract(year from d)::integer - extract(year from p)::integer))::date
              else (p + make_interval(years => extract(year from d)::integer - extract(year from p)::integer + 1))::date end
$$;

create or replace function public.ia_profile_set(p_name text, p_birthday text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; b date; n text := regexp_replace(coalesce(p_name, ''), '^\s+|\s+$', '', 'g');
begin
  m := public.ia_member();
  if char_length(n) > 40 or n ~ '[<>\n\r]' then
    raise exception 'Ad en çok 40 karakter olabilir.' using errcode = 'P0001';
  end if;
  if coalesce(p_birthday, '') <> '' then
    if p_birthday !~ '^\d{4}-\d{2}-\d{2}$' then raise exception 'Geçersiz tarih.' using errcode = 'P0001'; end if;
    begin b := p_birthday::date; exception when others then raise exception 'Geçersiz tarih.' using errcode = 'P0001'; end;
    if b > public.ia_today() or b < date '1900-01-01' then
      raise exception 'Doğum tarihi bugünden ileri olamaz.' using errcode = 'P0001';
    end if;
  end if;
  update public.ia_members set name = n, birthday = b where user_id = m.user_id;
  return public.ia_status();
end $$;

-- The morning round: on an anniversary, or every hundredth day together, both of
-- them hear about it (once). Server only.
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
      select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
        into targets from public.ia_push where user_id = m.user_id;
      continue when jsonb_array_length(targets) = 0;
      insert into public.ia_notified(space_id, person, kind, day) values (s.id, m.person, 'special', d)
      on conflict do nothing;
      get diagnostics fresh = row_count;
      continue when not fresh;
      plans := plans || jsonb_build_object('title', 'İkimize Ait', 'tag', 'special', 'targets', targets, 'body', body);
    end loop;
  end loop;
  -- birthdays: the partner hears a week before, the day before and on the day
  for m in select b.space_id, b.person, b.birthday, o.user_id as other, o.person as other_person
             from public.ia_members b join public.ia_members o on o.space_id = b.space_id and o.user_id <> b.user_id
            where b.birthday is not null loop
    body := case public.ia_next_day(m.birthday, d) - d
              when 0 then 'Bugün sevgilinin doğum günü 🎂'
              when 1 then 'Yarın sevgilinin doğum günü 🎁'
              when 7 then 'Sevgilinin doğum gününe bir hafta kaldı 🎁' end;
    continue when body is null;
    select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
      into targets from public.ia_push where user_id = m.other;
    continue when jsonb_array_length(targets) = 0;
    insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.other_person, 'birthday', d)
    on conflict do nothing;
    get diagnostics fresh = row_count;
    continue when not fresh;
    plans := plans || jsonb_build_object('title', 'İkimize Ait', 'tag', 'birthday', 'targets', targets, 'body', body);
  end loop;
  return plans;
end $$;

-- ---------------------------------------------------------------- pictures in file storage
-- Bucket ia-media, one folder per journal: <journal id>/<random id>.<jpg|png|webp>.
-- Is this path a freshly uploaded file of this journal that no other record uses?
create or replace function public.ia_store_free(p_space uuid, p_path text, p_id text) returns boolean
language sql stable security definer set search_path = public, pg_temp as $$
  select coalesce(p_path, '') ~ '^[0-9a-f-]{36}/[0-9a-f-]{36}\.(jpg|png|webp)$'
     and split_part(p_path, '/', 1) = p_space::text
     and exists (select 1 from storage.objects where bucket_id = 'ia-media' and name = p_path)
     and not exists (select 1 from public.ia_records where path = p_path and not (space_id = p_space and id = p_id))
$$;

-- What the storage rules ask: may the signed-in person put a file here / read this file?
create or replace function public.ia_store_ok(p_name text, p_write boolean) returns boolean
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; rec public.ia_records; n bigint; used bigint;
begin
  select * into m from public.ia_members where user_id = auth.uid();
  if not found or coalesce(p_name, '') !~ '^[0-9a-f-]{36}/[0-9a-f-]{36}\.(jpg|png|webp)$'
     or split_part(p_name, '/', 1) <> m.space_id::text then
    return false;
  end if;
  if p_write then
    -- one journal cannot fill the whole (free) file storage
    select count(*), coalesce(sum(coalesce((metadata->>'size')::bigint, 0)), 0) into n, used
      from storage.objects where bucket_id = 'ia-media' and name like m.space_id::text || '/%';
    return n < 20000 and used < 900000000;
  end if;
  select * into rec from public.ia_records where path = p_name and space_id = m.space_id and not deleted;
  if not found then return true; end if;                 -- just uploaded, not attached to a record yet
  -- a capsule from the other person stays sealed until its day, its picture included
  return not (rec.kind = 'capsule' and rec.person <> m.person
              and (rec.data->>'release') > to_char(public.ia_today(), 'YYYY-MM-DD'));
end $$;

-- An older record still carries its picture inside the row; a page that has just
-- copied it to file storage hands over the path, and the row lets go of the copy.
create or replace function public.ia_blob_move(p_id text, p_path text) returns boolean
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; rec public.ia_records;
begin
  m := public.ia_member();
  select * into rec from public.ia_records where space_id = m.space_id and id = p_id and not deleted for update;
  if not found or rec.blob is null then return false; end if;
  if rec.kind = 'capsule' and rec.person <> m.person
     and (rec.data->>'release') > to_char(public.ia_today(), 'YYYY-MM-DD') then return false; end if;
  if not public.ia_store_free(m.space_id, p_path, p_id) then return false; end if;
  update public.ia_records set path = p_path, blob = null where space_id = m.space_id and id = p_id;
  return true;
end $$;

-- Which records still carry their picture inside the row (a few at a time), so a
-- page can move them over. Sealed capsules from the other person are left to their sender.
create or replace function public.ia_blobs_inrow() returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  return coalesce((select jsonb_agg(id) from (
    select id from public.ia_records
     where space_id = m.space_id and not deleted and blob is not null
       and not (kind = 'capsule' and person <> m.person and (data->>'release') > to_char(public.ia_today(), 'YYYY-MM-DD'))
     order by rev limit 20) x), '[]'::jsonb);
end $$;

-- Files nobody points at any more (replaced or deleted pictures, interrupted uploads).
-- They are removed through the storage service by the nightly sweep. Server only.
create or replace function public.ia_store_orphans() returns jsonb
language sql stable security definer set search_path = public, pg_temp as $$
  select coalesce(jsonb_agg(name), '[]'::jsonb) from (
    select o.name from storage.objects o
     where o.bucket_id = 'ia-media' and o.created_at < now() - interval '2 hours'
       and not exists (select 1 from public.ia_records r where r.path = o.name and not r.deleted)
     order by o.created_at limit 500) x
$$;

revoke all on function public.ia_profile_set(text, text) from public, anon;
grant execute on function public.ia_profile_set(text, text) to authenticated;
revoke all on function public.ia_next_day(date, date) from public, anon, authenticated;
revoke all on function public.ia_set_since(text) from public, anon;
grant execute on function public.ia_set_since(text) to authenticated;
revoke all on function public.ia_blobs_inrow() from public, anon;
grant execute on function public.ia_blobs_inrow() to authenticated;
revoke all on function public.ia_blob_move(text, text) from public, anon;
grant execute on function public.ia_blob_move(text, text) to authenticated;
revoke all on function public.ia_store_ok(text, boolean) from public, anon;
grant execute on function public.ia_store_ok(text, boolean) to authenticated;
revoke all on function public.ia_store_free(uuid, text, text) from public, anon, authenticated;
revoke all on function public.ia_special_plan() from public, anon, authenticated;
revoke all on function public.ia_store_orphans() from public, anon, authenticated;
grant execute on function public.ia_special_plan() to service_role;
grant execute on function public.ia_store_orphans() to service_role;

-- The bucket and its two rules. Files are private; a signed-in member may add files
-- to the journal's own folder and read the ones the journal's records let them see.
insert into storage.buckets(id, name, public, file_size_limit, allowed_mime_types)
values ('ia-media', 'ia-media', false, 8388608, array['image/jpeg', 'image/png', 'image/webp'])
on conflict (id) do update set public = false, file_size_limit = excluded.file_size_limit, allowed_mime_types = excluded.allowed_mime_types;
drop policy if exists "ia media add" on storage.objects;
drop policy if exists "ia media read" on storage.objects;
create policy "ia media add" on storage.objects for insert to authenticated
  with check (bucket_id = 'ia-media' and public.ia_store_ok(name, true));
create policy "ia media read" on storage.objects for select to authenticated
  using (bucket_id = 'ia-media' and public.ia_store_ok(name, false));

revoke all on function public.ia_push_save(text, text, text) from public, anon;
revoke all on function public.ia_push_remove(text) from public, anon;
grant execute on function public.ia_push_save(text, text, text) to authenticated;
grant execute on function public.ia_push_remove(text) to authenticated;
revoke all on function public.ia_vapid(text, jsonb) from public, anon, authenticated;
revoke all on function public.ia_push_plan(uuid, text) from public, anon, authenticated;
revoke all on function public.ia_push_drop(text) from public, anon, authenticated;
grant execute on function public.ia_vapid(text, jsonb) to service_role;
grant execute on function public.ia_push_plan(uuid, text) to service_role;
grant execute on function public.ia_push_drop(text) to service_role;

-- Only signed-in accounts may call the page-facing functions; nobody may call the helpers.
revoke all on function public.ia_today() from public, anon, authenticated;
revoke all on function public.ia_member() from public, anon, authenticated;
revoke all on function public.ia_view(public.ia_records, text, date) from public, anon, authenticated;
revoke all on function public.ia_status() from public, anon;
revoke all on function public.ia_create() from public, anon;
revoke all on function public.ia_join(text) from public, anon;
revoke all on function public.ia_journal() from public, anon;
revoke all on function public.ia_save(text, text, text) from public, anon;
revoke all on function public.ia_pull(bigint) from public, anon;
revoke all on function public.ia_blob(text) from public, anon;
revoke all on function public.ia_put(jsonb, text, boolean) from public, anon;
revoke all on function public.ia_delete(text) from public, anon;
grant execute on function public.ia_status() to authenticated;
grant execute on function public.ia_create() to authenticated;
grant execute on function public.ia_join(text) to authenticated;
grant execute on function public.ia_journal() to authenticated;
grant execute on function public.ia_save(text, text, text) to authenticated;
grant execute on function public.ia_pull(bigint) to authenticated;
grant execute on function public.ia_blob(text) to authenticated;
grant execute on function public.ia_put(jsonb, text, boolean) to authenticated;
grant execute on function public.ia_delete(text) to authenticated;

notify pgrst, 'reload schema';

-- ---------------------------------------------------------------- the bell: notices kept for the page
-- The three scheduled rounds, rewritten so that every notice also lands in the
-- person's list, whether or not one of their devices takes notifications.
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
                 then 'Sevgilin bugünün sayfasını tamamladı; seninki seni bekliyor ♡'
                 else 'Bugünün sayfası seni bekliyor ♡' end;
    insert into public.ia_inbox(user_id, kind, body) values (m.user_id, 'remind', body);
    select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
      into targets from public.ia_push where user_id = m.user_id;
    continue when jsonb_array_length(targets) = 0;
    plans := plans || jsonb_build_object('title', 'Günün sayfası ♡', 'tag', 'remind', 'targets', targets, 'body', body);
  end loop;
  return plans;
end $$;

create or replace function public.ia_special_plan() returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare d date := public.ia_today(); s record; m record; n integer; yrs integer; body text; targets jsonb;
        plans jsonb := '[]'::jsonb; fresh boolean; cfg jsonb;
        morning boolean := extract(hour from now() at time zone 'Europe/Istanbul') >= 6;
begin
  -- a new version of the app is out (ia_version_check saw it): both of you hear it once
  select value into cfg from public.ia_config where key = 'version';
  if cfg ? 'pending' then
    update public.ia_config set value = (value - 'pending' - 'notes') || jsonb_build_object('announced', cfg->>'pending') where key = 'version';
    body := coalesce(nullif(cfg->>'notes', '') || ' ', '') || 'Görmek için uygulamayı kapatıp yeniden aç ♡';
    for m in select user_id from public.ia_members loop
      insert into public.ia_inbox(user_id, kind, body) values (m.user_id, 'update', body);
      select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
        into targets from public.ia_push where user_id = m.user_id;
      continue when jsonb_array_length(targets) = 0;
      plans := plans || jsonb_build_object('title', 'Yeni güncelleme ✨', 'tag', 'update', 'targets', targets, 'body', body);
    end loop;
  end if;
  -- the run just after midnight is for the envelopes only; anniversaries and birthdays wait for the morning
  if morning then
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
      plans := plans || jsonb_build_object('title', 'Özel bir gün 🎉', 'tag', 'special', 'targets', targets, 'body', body);
    end loop;
  end loop;
  -- birthdays: the partner hears a week before, the day before and on the day
  for m in select b.space_id, b.person, b.birthday, o.user_id as other, o.person as other_person
             from public.ia_members b join public.ia_members o on o.space_id = b.space_id and o.user_id <> b.user_id
            where b.birthday is not null loop
    body := case public.ia_next_day(m.birthday, d) - d
              when 0 then 'Bugün sevgilinin doğum günü 🎂'
              when 1 then 'Yarın sevgilinin doğum günü 🎁'
              when 7 then 'Sevgilinin doğum gününe bir hafta kaldı 🎁' end;
    continue when body is null;
    insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.other_person, 'birthday', d)
    on conflict do nothing;
    get diagnostics fresh = row_count;
    continue when not fresh;
    insert into public.ia_inbox(user_id, kind, body) values (m.other, 'birthday', body);
    select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
      into targets from public.ia_push where user_id = m.other;
    continue when jsonb_array_length(targets) = 0;
    plans := plans || jsonb_build_object('title', 'Doğum günü 🎂', 'tag', 'birthday', 'targets', targets, 'body', body);
  end loop;
  end if;
  -- time capsules: the moment the day comes (00:01, again at 09:00 if missed), the one it was written for hears it
  for m in select r.space_id, o.user_id as other, o.person as other_person, count(*) as n
             from public.ia_records r join public.ia_members o on o.space_id = r.space_id and o.person <> r.person
            where r.kind = 'capsule' and not r.deleted and r.data->>'release' = to_char(d, 'YYYY-MM-DD')
              and coalesce(r.data->>'opened', 'false') <> 'true'
            group by r.space_id, o.user_id, o.person loop
    body := case when m.n > 1 then m.n || ' zaman kapsülünün açılma günü geldi ✉ Bugün açabilirsin.'
                 else 'Zamanı geldi ✉ Sevgilinin kapattığı zaman kapsülü bugün açılabilir.' end;
    insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.other_person, 'capsuleDue', d)
    on conflict do nothing;
    get diagnostics fresh = row_count;
    continue when not fresh;
    insert into public.ia_inbox(user_id, kind, body) values (m.other, 'capsuleDue', body);
    select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
      into targets from public.ia_push where user_id = m.other;
    continue when jsonb_array_length(targets) = 0;
    plans := plans || jsonb_build_object('title', 'Zaman kapsülü ✉', 'tag', 'capsuleDue', 'targets', targets, 'body', body);
  end loop;
  return plans;
end $$;

-- The signed-in person's own list (newest first), and how many they have not seen.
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

-- Clearing the bell: the signed-in person's own list only.
create or replace function public.ia_inbox_clear() returns boolean
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  delete from public.ia_inbox where user_id = m.user_id;
  return true;
end $$;
revoke all on function public.ia_inbox_clear() from public, anon;
grant execute on function public.ia_inbox_clear() to authenticated;

-- a love note in one's own words: kept on the member for a few minutes, the notifier reads it from there
alter table public.ia_members add column if not exists love_text text;
alter table public.ia_members add column if not exists love_at timestamptz;
create or replace function public.ia_love_set(p_text text) returns boolean
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; t text := btrim(regexp_replace(coalesce(p_text, ''), '\s+', ' ', 'g'));
begin
  m := public.ia_member();
  if char_length(t) < 1 or char_length(t) > 240 then raise exception 'love-text'; end if;
  update public.ia_members set love_text = t, love_at = now() where user_id = m.user_id;
  return true;
end $$;
revoke all on function public.ia_love_set(text) from public, anon;
grant execute on function public.ia_love_set(text) to authenticated;

-- every ten minutes: has a new version of the page been published? (version.json on the site)
-- The answer to the previous check is read now; a change is announced through ia_special_plan.
create or replace function public.ia_version_check() returns text
language plpgsql security definer set search_path = public, pg_temp as $$
declare cfg jsonb; code integer; body text; v text; notes text;
begin
  select value into cfg from public.ia_config where key = 'version';
  cfg := coalesce(cfg, '{}'::jsonb);
  if cfg ? 'req' then
    select r.status_code, r.content into code, body from net._http_response r where r.id = (cfg->>'req')::bigint;
    if code = 200 then
      begin
        v := left(btrim((body::jsonb)->>'v'), 40);
        notes := left(btrim(coalesce((body::jsonb)->>'not', '')), 120);
      exception when others then v := null;
      end;
      if coalesce(v, '') <> '' and v ~ '^[0-9]{8,14}$' and v > coalesce(cfg->>'seen', '') then
        if cfg ? 'seen' then cfg := cfg || jsonb_build_object('pending', v, 'notes', notes); end if;
        cfg := cfg || jsonb_build_object('seen', v);
      end if;
    end if;
  end if;
  cfg := cfg || jsonb_build_object('req', net.http_get(url := 'https://canmuhammed012.github.io/ikimize-ait/version.json?t=' || extract(epoch from now())::bigint));
  insert into public.ia_config(key, value) values ('version', cfg) on conflict (key) do update set value = excluded.value;
  if cfg ? 'pending' then
    perform net.http_post(url := 'https://olobltglmbeazloffydf.supabase.co/functions/v1/ia-notify',
      headers := '{"Content-Type":"application/json"}'::jsonb,
      body := jsonb_build_object('action', 'special', 'secret', (select value->>'secret' from public.ia_config where key = 'cron')));
  end if;
  return coalesce(cfg->>'seen', '');
end $$;
revoke all on function public.ia_version_check() from public, anon, authenticated;
