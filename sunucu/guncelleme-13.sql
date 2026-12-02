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
    body := 'Sevgilin: ' || (array['Seni çok seviyorum ❤️','Seni çok özlüyorum 🥺','Aklımdasın ♡','Sana sarılmak istiyorum 🤗','Sana bir öpücük gönderdim 😘',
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
    body := 'Sevgilin: ' || m.love_text;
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
                            'title', 'İkimize Ait', 'body', body, 'tag', tag, 'targets', targets);
end $$;
