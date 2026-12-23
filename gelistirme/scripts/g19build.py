"""guncelleme-19.sql = g19-govde.sql + ia_push_plan (v18'in üstüne: günaydın, iyi geceler, hayal kumbarası, mesaja tepki)."""
import sys
root = sys.argv[1]
body = open(root + '/sunucu/g19-govde.sql', encoding='utf-8').read()
v18 = open(root + '/sunucu/guncelleme-18.sql', encoding='utf-8').read()
a = v18.index('create or replace function public.ia_push_plan')
b = v18.index("end $$;", a) + len("end $$;")
f = v18[a:b]
def rep(old, new):
    global f
    assert f.count(old) == 1, old
    f = f.replace(old, new)
rep("    when 'goal' then 'Sevgilin bu haftanın çift görevini tamamladı 🎯 Sıra sende'\n",
    "    when 'goal' then 'Sevgilin bu haftanın çift görevini tamamladı 🎯 Sıra sende'\n"
    "    when 'morning' then 'Sevgilin sana günaydın dedi ☀️'\n"
    "    when 'night' then 'Sevgilin sana iyi geceler dedi 🌙 Tatlı rüyalar'\n"
    "    when 'jar' then 'Sevgilin hayal kumbaranıza bir şey ekledi 🫙'\n"
    "    when 'jarNew' then 'Sevgilin yeni bir hayal kurdu 🫙 Birlikte dolduralım'\n"
    "    when 'jarDone' then 'Hayal kumbaranız doldu! 🎉 Hayaliniz gerçek oluyor'\n")
rep("'^react:(answer|note|photo|sketch|song):", "'^react:(answer|note|photo|sketch|song|message):")
rep("when 'sketch' then 'çizimine' else 'şarkına' end", "when 'sketch' then 'çizimine' when 'message' then 'mesajına' else 'şarkına' end")
rep("  elsif p_kind = 'nudge' then\n", "  elsif p_kind = 'jar' then\n    once := p_kind || ':' || to_char(now() at time zone 'Europe/Istanbul', 'HH24') || ':' || (extract(minute from now())::int / 20);\n  elsif p_kind = 'nudge' then\n")
rep("when 'goal' then 'Haftanın görevi 🎯' else", "when 'goal' then 'Haftanın görevi 🎯' when 'morning' then 'Günaydın ☀️' when 'night' then 'İyi geceler 🌙'\n                              when 'jar' then 'Hayal kumbaramız 🫙' when 'jarNew' then 'Yeni bir hayal 🫙' when 'jarDone' then 'Hayalimiz doldu 🎉' else")
open(root + '/sunucu/guncelleme-19.sql', 'w', encoding='utf-8').write(body + '\n' + f + '\n')
# one line for the dashboard's SQL editor: no comments, no line breaks
lines = []
for line in (body + '\n' + f).split('\n'):
    t = line.strip()
    if not t or t.startswith('--'):
        continue
    assert ' -- ' not in t, t
    lines.append(t)
one = ' '.join(lines)
open(root + '/gelistirme/g19-tek-satir.sql', 'w', encoding='utf-8').write(one)
print(len(one))
