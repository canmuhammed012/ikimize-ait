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

create or replace function public.ia_love_set(p_text text) returns boolean
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; t text := btrim(regexp_replace(coalesce(p_text, ''), '\s+', ' ', 'g'));
begin
  m := public.ia_member();
  if char_length(t) < 1 or char_length(t) > 240 then raise exception 'love-text'; end if;
  update public.ia_members set love_text = t, love_at = now() where user_id = m.user_id;
  return true;
end $$;
