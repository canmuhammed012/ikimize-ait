"""guncelleme-21.sql = g21-govde.sql + ia_push_plan (v20'nin üstüne: dokunuşlar ve Unutma beni isteği)."""
import sys, re
root = sys.argv[1]
body = open(root + '/sunucu/g21-govde.sql', encoding='utf-8').read()
v20 = open(root + '/sunucu/guncelleme-20.sql', encoding='utf-8').read()
a = v20.index('create or replace function public.ia_push_plan')
b = v20.index("end $$;", a) + len("end $$;")
f = v20[a:b]
def rep(old, new):
    global f
    assert f.count(old) == 1, old
    f = f.replace(old, new)
rep("    when 'gameInvite' then coalesce(nullif(btrim(m.name), ''), 'Sevgilin') || ' oyun başlattı 🎮 Katılmak için dokun'\n",
    "    when 'gameInvite' then coalesce(nullif(btrim(m.name), ''), 'Sevgilin') || ' oyun başlattı 🎮 Katılmak için dokun'\n"
    "    when 'touch:hug' then coalesce(nullif(btrim(m.name), ''), 'Sevgilin') || ' sana sarıldı 🤗'\n"
    "    when 'touch:kiss' then coalesce(nullif(btrim(m.name), ''), 'Sevgilin') || ' sana bir öpücük gönderdi 😘'\n"
    "    when 'touch:think' then coalesce(nullif(btrim(m.name), ''), 'Sevgilin') || ' seni düşünüyor 💭'\n"
    "    when 'touch:miss' then coalesce(nullif(btrim(m.name), ''), 'Sevgilin') || ' seni özledi 🥺'\n"
    "    when 'aboutAsk' then coalesce(nullif(btrim(m.name), ''), 'Sevgilin') || ' senin “Unutma beni” listeni merak ediyor 📝 Biraz doldurur musun?'\n")
rep("  elsif p_kind = 'gameInvite' then\n", "  elsif p_kind ~ '^touch:' then\n    once := 'touch:' || to_char(clock_timestamp() at time zone 'Europe/Istanbul', 'HH24:MI:SS.MS');\n  elsif p_kind = 'gameInvite' then\n")
rep("when 'gameInvite' then 'Oyun daveti 🎮' else", "when 'gameInvite' then 'Oyun daveti 🎮' when 'touch' then 'Dokunuş 💞' when 'aboutAsk' then 'Unutma beni 📝' else")
# the tag of a touch is 'touch' (one notification slot, not one per kind)
rep("  parts := regexp_match(p_kind, '^love:(media|msg):([0-9]{1,18})$');", "  if p_kind ~ '^touch:(hug|kiss|think|miss)$' then tag := 'touch'; end if;\n  parts := regexp_match(p_kind, '^love:(media|msg):([0-9]{1,18})$');")
# places on the map: a new place, new photos of a place
rep("msg public.ia_messages; media_msg boolean := false;", "msg public.ia_messages; media_msg boolean := false; pname text; pn int;")
rep("  if p_kind ~ '^touch:(hug|kiss|think|miss)$' then tag := 'touch'; end if;\n",
    "  if p_kind ~ '^touch:(hug|kiss|think|miss)$' then tag := 'touch'; end if;\n"
    "  parts := regexp_match(p_kind, '^place(Photo)?:([0-9]{1,18})(?::([1-8]))?$');\n"
    "  if parts is not null then\n"
    "    select name, jsonb_array_length(photos) into pname, pn from public.ia_places where id = parts[2]::bigint and space_id = m.space_id;\n"
    "    if found then\n"
    "      tag := 'place';\n"
    "      body := coalesce(nullif(btrim(m.name), ''), 'Sevgilin') || case when parts[1] is null\n"
    "        then ' “' || pname || '” anınızı haritaya ekledi 📍' || case when pn > 0 then ' (' || pn || ' fotoğrafla)' else '' end\n"
    "        else ' “' || pname || '” anılarınıza ' || coalesce(parts[3], '1') || ' fotoğraf ekledi 📷' end;\n"
    "    end if;\n"
    "  end if;\n")
rep("  elsif p_kind ~ '^touch:' then\n", "  elsif tag = 'place' then\n    once := p_kind || ':' || to_char(clock_timestamp() at time zone 'Europe/Istanbul', 'HH24:MI:SS');\n  elsif p_kind ~ '^touch:' then\n")
rep("when 'touch' then 'Dokunuş 💞'", "when 'touch' then 'Dokunuş 💞' when 'place' then 'Anı haritası 📍'")
open(root + '/sunucu/guncelleme-21.sql', 'w', encoding='utf-8').write(body + '\n' + f + '\n')
lines = []
for line in (body + '\n' + f).split('\n'):
    t = line.strip()
    if not t or t.startswith('--'):
        continue
    t = re.sub(r'\s+-- .*$', '', t)
    lines.append(t)
one = ' '.join(lines)
open(root + '/gelistirme/g21-tek-satir.sql', 'w', encoding='utf-8').write(one)
print(len(one))
