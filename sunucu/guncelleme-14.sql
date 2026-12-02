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
    body := 'Yeni güncelleme geldi ✨ ' || coalesce(nullif(cfg->>'notes', '') || ' ', '') || 'Görmek için uygulamayı kapatıp yeniden aç ♡';
    for m in select user_id from public.ia_members loop
      insert into public.ia_inbox(user_id, kind, body) values (m.user_id, 'update', body);
      select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
        into targets from public.ia_push where user_id = m.user_id;
      continue when jsonb_array_length(targets) = 0;
      plans := plans || jsonb_build_object('title', 'İkimize Ait', 'tag', 'update', 'targets', targets, 'body', body);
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
    insert into public.ia_notified(space_id, person, kind, day) values (m.space_id, m.other_person, 'birthday', d)
    on conflict do nothing;
    get diagnostics fresh = row_count;
    continue when not fresh;
    insert into public.ia_inbox(user_id, kind, body) values (m.other, 'birthday', body);
    select coalesce(jsonb_agg(jsonb_build_object('endpoint', endpoint, 'p256dh', p256dh, 'auth', auth)), '[]'::jsonb)
      into targets from public.ia_push where user_id = m.other;
    continue when jsonb_array_length(targets) = 0;
    plans := plans || jsonb_build_object('title', 'İkimize Ait', 'tag', 'birthday', 'targets', targets, 'body', body);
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
    plans := plans || jsonb_build_object('title', 'İkimize Ait', 'tag', 'capsuleDue', 'targets', targets, 'body', body);
  end loop;
  return plans;
end $$;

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

select cron.schedule('ia-version', '*/10 * * * *', 'select public.ia_version_check()');
insert into public.ia_config(key, value) values ('version', '{"seen":"0"}'::jsonb) on conflict (key) do nothing;
select public.ia_version_check();
