// Test helper: fills in whatever is still missing of today's page for one person, straight in the database,
// so the other one's surprise opens for them. usage: await finishDay('ceren@test.local')
const post=(p,t)=>fetch('http://127.0.0.1:8787'+p,{method:'POST',body:t});
module.exports=async function finishDay(email){
  const jpeg=require('fs').readFileSync('/home/claude/test/photo.jpg').toString('base64');
  const sql=`do $$ declare sp uuid; per text; d date := public.ia_today(); r bigint; k text; key text;
begin
  select m.space_id, m.person into sp, per from public.ia_members m join auth.users u on u.id = m.user_id where u.email = '${email}';
  insert into public.ia_entries(space_id, day, person, mood, answer, note, choice)
  values (sp, d, per, 'mutlu', 'Bugün de seninle.', 'Akşam görüşürüz ♡', '0120')
  on conflict (space_id, day, person) do update set
    mood = case when public.ia_entries.mood = '' then excluded.mood else public.ia_entries.mood end,
    answer = case when public.ia_entries.answer = '' then excluded.answer else public.ia_entries.answer end,
    note = case when public.ia_entries.note = '' then excluded.note else public.ia_entries.note end,
    choice = case when public.ia_entries.choice ~ '^[0-3]{3,4}$' then public.ia_entries.choice else excluded.choice end;
  foreach k in array array['photo','sketch'] loop
    key := to_char(d, 'YYYY-MM-DD') || '/' || per || '/' || k;
    continue when exists (select 1 from public.ia_records where space_id = sp and id = key and not deleted);
    update public.ia_spaces set rev = rev + 1 where id = sp returning rev into r;
    insert into public.ia_records(space_id, id, kind, person, data, blob, path, blob_rev, rev, deleted, updated_at)
    select sp, key, kind, per, data || jsonb_build_object('id', key, 'day', to_char(d, 'YYYY-MM-DD'), 'person', per),
           case when k = 'photo' then 'data:image/jpeg;base64,${jpeg}' end, null, case when k = 'photo' then r end, r, false, now()
      from public.ia_records where space_id = sp and kind = k and not deleted order by rev desc limit 1
    on conflict (space_id, id) do update set data = excluded.data, blob = excluded.blob, path = excluded.path,
      blob_rev = excluded.blob_rev, rev = excluded.rev, deleted = false, updated_at = now();
  end loop;
end $$;`;
  const r=await post('/__sql',sql);return r.json();
};
