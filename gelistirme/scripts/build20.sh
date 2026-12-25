#!/bin/bash
# Güncelleme 20: new19.html üstüne. usage: build20.sh <depo kökü>
set -e
cd "$1"
V=$(TZ=Europe/Istanbul date +%Y%m%d%H%M)
python3 gelistirme/scripts/g20build.py "$1"
python3 gelistirme/scripts/r20.py work/new19.html work/new20a.html $V
python3 gelistirme/scripts/r20game.py work/new20a.html work/new20b.html gelistirme/oyun/oyun.json
python3 gelistirme/scripts/r20ui.py work/new20b.html work/new20.html
python3 -c "
s=open('work/new20.html',encoding='utf-8').read();open('work/new20.js','w',encoding='utf-8').write(s[s.rindex('<script>')+8:s.rindex('</script>')])
t=s.replace(\"const cloud={url:'https://olobltglmbeazloffydf.supabase.co',key:'sb_publishable_-jKPUHzzcP_a7xQyVh4UMw_HjtblugL'};\",\"const cloud={url:'http://127.0.0.1:8787',key:'testkey'};\",1);assert t!=s;open('test/www/cloud.html','w',encoding='utf-8').write(t)"
node --check work/new20.js
python3 -c "import json,sys;print(json.dumps({'v':sys.argv[1],'not':'Yeni görünüm: anında giden mesajlar, kendiliğinden yenilenen ekran, çift puanı, seviyeler ve günün çift görevleri ✨'},ensure_ascii=False))" "$V" > work/version20.json
echo BUILD20_OK $V
