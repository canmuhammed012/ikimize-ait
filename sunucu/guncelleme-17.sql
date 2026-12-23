-- İkimize Ait · güncelleme 17
-- 1) ruh hâli 10 seçenek  2) anlık mesajların kalıcı geçmişi (ia_messages)
-- 3) hazır mesajlar 20'ye çıktı, mesaj aralığı 10 saniye  4) kendi mesajın 200 karaktere kadar

create table if not exists public.ia_messages(
  id bigserial primary key,
  space_id uuid not null references public.ia_spaces(id) on delete cascade,
  person text not null check (person in ('self','partner')),
  body text not null check (char_length(body) between 1 and 300),
  created_at timestamptz not null default now(),
  seen_at timestamptz
);
create index if not exists ia_messages_space on public.ia_messages(space_id, id desc);
alter table public.ia_messages enable row level security;
revoke all on public.ia_messages from anon, authenticated;

-- the two love notes sent before this update: kept from the bell, so the history does not start empty
insert into public.ia_messages(space_id, person, body, created_at, seen_at)
select o.space_id, o.person, i.body, i.created_at, i.read_at
  from public.ia_inbox i
  join public.ia_members r on r.user_id = i.user_id
  join public.ia_members o on o.space_id = r.space_id and o.user_id <> r.user_id
 where i.kind = 'love'
   and not exists (select 1 from public.ia_messages x where x.space_id = o.space_id and x.created_at = i.created_at);

create or replace function public.ia_messages(p_before bigint default null) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; items jsonb;
begin
  m := public.ia_member();
  select coalesce(jsonb_agg(jsonb_build_object('id', x.id, 'mine', x.person = m.person, 'body', x.body,
           'seen', x.seen_at is not null,
           'at', to_char(x.created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')) order by x.id desc), '[]'::jsonb)
    into items
    from (select * from public.ia_messages
           where space_id = m.space_id and (p_before is null or id < p_before)
           order by id desc limit 40) x;
  -- whatever the other one wrote to you is now read
  update public.ia_messages set seen_at = now()
   where space_id = m.space_id and person <> m.person and seen_at is null;
  return jsonb_build_object('items', items,
    'more', exists (select 1 from public.ia_messages where space_id = m.space_id
                     and id < coalesce((select min((e->>'id')::bigint) from jsonb_array_elements(items) e), 0)));
end $$;
revoke all on function public.ia_messages(bigint) from public, anon;
grant execute on function public.ia_messages(bigint) to authenticated;

create or replace function public.ia_love_set(p_text text) returns boolean
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; t text := btrim(regexp_replace(coalesce(p_text, ''), '\s+', ' ', 'g'));
begin
  m := public.ia_member();
  if char_length(t) < 1 or char_length(t) > 200 then raise exception 'love-text'; end if;
  update public.ia_members set love_text = t, love_at = now() where user_id = m.user_id;
  return true;
end $$;
revoke all on function public.ia_love_set(text) from public, anon;
grant execute on function public.ia_love_set(text) to authenticated;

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
    if v not in ('huzurlu', 'mutlu', 'dalgın', 'yorgun', 'üzgün', 'enerjik', 'aşık', 'özlemli', 'stresli', 'hasta') then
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
    -- messages are a little chat now: one every ten seconds at most
    once := 'love:' || to_char(now() at time zone 'Europe/Istanbul', 'HH24:MI') || ':' || (floor(extract(second from now()))::int / 10);
  elsif p_kind = 'nudge' then
    once := p_kind || ':' || to_char(now() at time zone 'Europe/Istanbul', 'HH24');
  end if;
  insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.person, once, public.ia_today())
  on conflict do nothing;
  get diagnostics fresh = row_count;
  if not fresh then return jsonb_build_object('send', false, 'why', 'already-today'); end if;
  insert into public.ia_inbox(user_id, kind, body) values (other, tag, body);
  -- every little message is also kept, so both of you can read the conversation back
  if tag = 'love' then
    insert into public.ia_messages(space_id, person, body) values (m.space_id, m.person, body);
  end if;
  select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
    into targets from public.ia_push where user_id = other;
  return jsonb_build_object('send', jsonb_array_length(targets) > 0, 'why', case when jsonb_array_length(targets) > 0 then 'ok' else 'no-device' end,
                            'title', case tag when 'flow' then 'Sayfası tamam ✨' when 'note' then 'Yeni bir not 💌' when 'capsule' then 'Zaman kapsülü ✉'
                              when 'relay' then 'Ortak çizim ✎' when 'relayDone' then 'Ortak çizim ✎' when 'song' then 'Günün şarkısı ♪'
                              when 'nudge' then 'Seni bekliyor 🫶' when 'react' then 'Yeni bir tepki 💞' when 'quiz' then 'Bugünün quizi 🎯'
                              when 'love' then 'Sevgilinden 💌' else 'Sevgilinden ♡' end,
                            'body', body, 'tag', tag, 'targets', targets);
end $$;
