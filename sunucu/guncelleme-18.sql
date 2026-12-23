-- İkimize Ait · güncelleme 18
-- 1) mesajlarda fotoğraf ve sesli not  2) okunmamış mesaj sayısı (ia_messages_peek)  3) haftalık çift görevi bildirimi
alter table public.ia_messages add column if not exists kind text not null default 'text';
alter table public.ia_messages add column if not exists media text;
do $$ begin
  alter table public.ia_messages add constraint ia_messages_kind check (kind in ('text', 'photo', 'voice'));
exception when duplicate_object then null; end $$;

create or replace function public.ia_messages(p_before bigint default null) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare m public.ia_members; items jsonb;
begin
  m := public.ia_member();
  select coalesce(jsonb_agg(jsonb_build_object('id', x.id, 'mine', x.person = m.person, 'body', x.body, 'kind', x.kind,
           'seen', x.seen_at is not null,
           'at', to_char(x.created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')) order by x.id desc), '[]'::jsonb)
    into items
    from (select id, person, body, kind, seen_at, created_at from public.ia_messages
           where space_id = m.space_id and (p_before is null or id < p_before)
           order by id desc limit 40) x;
  update public.ia_messages set seen_at = now()
   where space_id = m.space_id and person <> m.person and seen_at is null;
  return jsonb_build_object('items', items,
    'more', exists (select 1 from public.ia_messages where space_id = m.space_id
                     and id < coalesce((select min((e->>'id')::bigint) from jsonb_array_elements(items) e), 0)));
end $$;

-- how many of the other one's messages are still unread, and the last message, without marking anything read
create or replace function public.ia_messages_peek() returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members; last public.ia_messages;
begin
  m := public.ia_member();
  select * into last from public.ia_messages where space_id = m.space_id order by id desc limit 1;
  return jsonb_build_object(
    'unread', (select count(*) from public.ia_messages where space_id = m.space_id and person <> m.person and seen_at is null),
    'last', case when last.id is null then null else jsonb_build_object('mine', last.person = m.person, 'body', last.body, 'kind', last.kind,
             'at', to_char(last.created_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"')) end);
end $$;

-- a photo or a voice note into the conversation; the notifier is told afterwards with love:media:<id>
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
    if p_media is null or char_length(p_media) > 3000000 or p_media !~ '^data:audio/(mp4|webm|ogg|mpeg|aac|x-m4a)(;codecs=[A-Za-z0-9.,"-]+)?;base64,[A-Za-z0-9+/]+={0,2}$' then
      raise exception 'Sesli mesaj gönderilemedi.' using errcode = 'P0001';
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

create or replace function public.ia_message_media(p_id bigint) returns text
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare m public.ia_members;
begin
  m := public.ia_member();
  return (select media from public.ia_messages where id = p_id and space_id = m.space_id);
end $$;
revoke all on function public.ia_message_media(bigint) from public, anon;
grant execute on function public.ia_message_media(bigint) to authenticated;
revoke all on function public.ia_messages_peek() from public, anon;
grant execute on function public.ia_messages_peek() to authenticated;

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
  if tag = 'love' and not media_msg then
    insert into public.ia_messages(space_id, person, body) values (m.space_id, m.person, body);
  end if;
  select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
    into targets from public.ia_push where user_id = other;
  return jsonb_build_object('send', jsonb_array_length(targets) > 0, 'why', case when jsonb_array_length(targets) > 0 then 'ok' else 'no-device' end,
                            'title', case tag when 'flow' then 'Sayfası tamam ✨' when 'note' then 'Yeni bir not 💌' when 'capsule' then 'Zaman kapsülü ✉'
                              when 'relay' then 'Ortak çizim ✎' when 'relayDone' then 'Ortak çizim ✎' when 'song' then 'Günün şarkısı ♪'
                              when 'nudge' then 'Seni bekliyor 🫶' when 'react' then 'Yeni bir tepki 💞' when 'quiz' then 'Bugünün quizi 🎯'
                              when 'love' then 'Sevgilinden 💌' when 'goal' then 'Haftanın görevi 🎯' else 'Sevgilinden ♡' end,
                            'body', body, 'tag', tag, 'targets', targets);
end $$;
