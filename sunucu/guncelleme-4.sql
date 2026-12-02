-- İkimize Ait · update 4: profile, the day they count from, pictures in file storage

-- what each of them tells about themselves
alter table public.ia_members add column if not exists name text not null default '';
alter table public.ia_members add column if not exists birthday date;
-- the day the two of them count from
alter table public.ia_spaces add column if not exists since date;
-- a picture kept in file storage (bucket ia-media) instead of inside the row
alter table public.ia_records add column if not exists path text;
create unique index if not exists ia_records_path on public.ia_records(path) where path is not null;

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
    'since', (select to_char(since, 'YYYY-MM-DD') from public.ia_spaces where id = m.space_id));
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
     or v_kind is null or v_kind not in ('photo', 'sketch', 'capsule', 'relay', 'star', 'plan')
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
              when 0 then 'Bugün partnerinin doğum günü 🎂'
              when 1 then 'Yarın partnerinin doğum günü 🎁'
              when 7 then 'Partnerinin doğum gününe bir hafta kaldı 🎁' end;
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
