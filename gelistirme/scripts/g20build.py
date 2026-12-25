"""guncelleme-20.sql = g20-govde.sql + ia_push_plan (v19'un üstüne: her mesaj kendi bildirimini alır, 10 sn kovası yok)."""
import sys, re
root = sys.argv[1]
body = open(root + '/sunucu/g20-govde.sql', encoding='utf-8').read()
v19 = open(root + '/sunucu/guncelleme-19.sql', encoding='utf-8').read()
a = v19.index('create or replace function public.ia_push_plan')
b = v19.index("end $$;", a) + len("end $$;")
f = v19[a:b]
def rep(old, new):
    global f
    assert f.count(old) == 1, old
    f = f.replace(old, new)
rep("'^love:media:([0-9]{1,18})$'", "'^love:(media|msg):([0-9]{1,18})$'")
rep("id = parts[1]::bigint", "id = parts[2]::bigint")
rep("and kind <> 'text'", "and (kind = 'text') = (parts[1] = 'msg')")
rep("when 'photo' then '📷 Sana bir fotoğraf gönderdi' else '🎤 Sana sesli mesaj gönderdi' end",
    "when 'photo' then '📷 Sana bir fotoğraf gönderdi' when 'voice' then '🎤 Sana sesli mesaj gönderdi' else msg.body end")
m = re.search(r"\n(\s*)elsif tag = 'love' then\n", f)
assert m and f.count("elsif tag = 'love' then") == 1
f = f.replace(m.group(0), "\n" + m.group(1) + "elsif media_msg then\n" + m.group(1) + "  once := 'msg:' || msg.id;" + m.group(0), 1)
rep("    when 'jarDone' then 'Hayal kumbaranız doldu! 🎉 Hayaliniz gerçek oluyor'\n",
    "    when 'jarDone' then 'Hayal kumbaranız doldu! 🎉 Hayaliniz gerçek oluyor'\n"
    "    when 'game' then 'Sevgilin günün oyununu oynadı 🎮 Bakalım onu geçebilecek misin?'\n"
    "    when 'gameDone' then 'Günün oyunu bitti 🏆 Kazanan belli oldu, sonuçlara bak!'\n"
    "    when 'gameInvite' then coalesce(nullif(btrim(m.name), ''), 'Sevgilin') || ' oyun başlattı 🎮 Katılmak için dokun'\n")
rep("when 'jarDone' then 'Hayalimiz doldu 🎉' else", "when 'jarDone' then 'Hayalimiz doldu 🎉' when 'game' then 'Günün oyunu 🎮' when 'gameDone' then 'Günün oyunu 🏆' when 'gameInvite' then 'Oyun daveti 🎮' else")
rep("  elsif p_kind = 'jar' then\n", "  elsif p_kind = 'gameInvite' then\n    once := p_kind || ':' || to_char(now() at time zone 'Europe/Istanbul', 'HH24:MI:SS');\n  elsif p_kind = 'jar' then\n")
open(root + '/sunucu/guncelleme-20.sql', 'w', encoding='utf-8').write(body + '\n' + f + '\n')
lines = []
for line in (body + '\n' + f).split('\n'):
    t = line.strip()
    if not t or t.startswith('--'):
        continue
    t = re.sub(r'\s+-- .*$', '', t)
    lines.append(t)
one = ' '.join(lines)
open(root + '/gelistirme/g20-tek-satir.sql', 'w', encoding='utf-8').write(one)
print(len(one))
