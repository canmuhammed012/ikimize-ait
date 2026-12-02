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
  if parts is not null and parts[2] in ('❤️','😂','🥹','😍','🔥','👏','😮','🤗') then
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

update public.ia_inbox set body = substr(body, 11) where kind = 'love' and body like 'Sevgilin: %';
