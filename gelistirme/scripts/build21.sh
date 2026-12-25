#!/bin/bash
# Güncelleme 21: new20.html üstüne. usage: build21.sh <depo kökü>
set -e
cd "$1"
V=$(TZ=Europe/Istanbul date +%Y%m%d%H%M)
python3 gelistirme/scripts/g21build.py "$1"
python3 gelistirme/scripts/r21.py work/new20.html work/new21.html $V
python3 -c "
s=open('work/new21.html',encoding='utf-8').read();open('work/new21.js','w',encoding='utf-8').write(s[s.rindex('<script>')+8:s.rindex('</script>')])
t=s.replace(\"const cloud={url:'https://olobltglmbeazloffydf.supabase.co',key:'sb_publishable_-jKPUHzzcP_a7xQyVh4UMw_HjtblugL'};\",\"const cloud={url:'http://127.0.0.1:8787',key:'testkey'};\",1);assert t!=s;open('test/www/cloud.html','w',encoding='utf-8').write(t)"
node --check work/new21.js
python3 -c "import json,sys;print(json.dumps({'v':sys.argv[1],'not':'Yeni: tek dokunuşla sarıl ve öp 🤗, Unutma beni listesi 📝, anı haritası 📍 ve uygulama kilidi 🔒'},ensure_ascii=False))" "$V" > work/version21.json
echo BUILD21_OK $V
