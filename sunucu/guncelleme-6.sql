-- Güncelleme 6: emoji tepkileri (kayıt türü 'react') ve tepki bildirimi.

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
       or coalesce(p_record->>'emoji', '') not in ('❤️','😂','🥹','😍','🔥','👏','😮','🤗')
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

create or replace function public.ia_push_plan(p_user uuid, p_kind text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; other uuid; body text; targets jsonb; fresh boolean; tag text := p_kind; parts text[];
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
  -- react:<what>:<emoji>:<day> — a single emoji on something the partner shared
  parts := regexp_match(p_kind, '^react:(answer|note|photo|sketch|song):([^:]{1,16}):(\d{4}-\d{2}-\d{2})$');
  if parts is not null and parts[2] in ('❤️','😂','🥹','😍','🔥','👏','😮','🤗') then
    tag := 'react';
    body := 'Partnerin ' || case parts[1] when 'answer' then 'cevabına' when 'note' then 'notuna' when 'photo' then 'fotoğrafına'
                                       when 'sketch' then 'çizimine' else 'şarkına' end || ' ' || parts[2] || ' bıraktı';
  end if;
  if body is null then return jsonb_build_object('send', false, 'why', 'unknown-kind'); end if;
  select user_id into other from public.ia_members where space_id = m.space_id and user_id <> p_user;
  if not found then return jsonb_build_object('send', false, 'why', 'alone'); end if;
  insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.person, p_kind, public.ia_today())
  on conflict do nothing;
  get diagnostics fresh = row_count;
  if not fresh then return jsonb_build_object('send', false, 'why', 'already-today'); end if;
  insert into public.ia_inbox(user_id, kind, body) values (other, tag, body);
  select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
    into targets from public.ia_push where user_id = other;
  return jsonb_build_object('send', jsonb_array_length(targets) > 0, 'why', case when jsonb_array_length(targets) > 0 then 'ok' else 'no-device' end,
                            'title', 'İkimize Ait', 'body', body, 'tag', tag, 'targets', targets);
end $$;
