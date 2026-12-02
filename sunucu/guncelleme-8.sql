-- Güncelleme 8: zaman kapsülünün açılma günü sabahı alıcısına bildirim; bildirimleri temizleme.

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
              when 0 then 'Bugün partnerinin doğum günü 🎂'
              when 1 then 'Yarın partnerinin doğum günü 🎁'
              when 7 then 'Partnerinin doğum gününe bir hafta kaldı 🎁' end;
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
  -- time capsules: on the morning an envelope may be opened, the one it was written for hears it
  for m in select r.space_id, o.user_id as other, o.person as other_person, count(*) as n
             from public.ia_records r join public.ia_members o on o.space_id = r.space_id and o.person <> r.person
            where r.kind = 'capsule' and not r.deleted and r.data->>'release' = to_char(d, 'YYYY-MM-DD')
              and coalesce(r.data->>'opened', 'false') <> 'true'
            group by r.space_id, o.user_id, o.person loop
    body := case when m.n > 1 then m.n || ' zaman kapsülünün açılma günü geldi ✉ Bugün açabilirsin.'
                 else 'Zamanı geldi ✉ Partnerinin kapattığı zaman kapsülü bugün açılabilir.' end;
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
