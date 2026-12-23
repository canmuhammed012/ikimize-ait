#!/bin/bash
# Güncelleme 19: r18 çıktısının üstüne. usage: build19.sh <depo kökü>
set -e
cd "$1"
V=$(TZ=Europe/Istanbul date +%Y%m%d%H%M)
python3 gelistirme/scripts/bank19.py work/icerik2.json work/icerik3.json
python3 gelistirme/scripts/g19build.py "$1"
python3 gelistirme/scripts/r19.py work/new18.html work/new19.html work/icerik3.json $V
python3 -c "
s=open('work/new19.html',encoding='utf-8').read();open('work/new19.js','w',encoding='utf-8').write(s[s.rindex('<script>')+8:s.rindex('</script>')])
t=s.replace(\"const cloud={url:'https://olobltglmbeazloffydf.supabase.co',key:'sb_publishable_-jKPUHzzcP_a7xQyVh4UMw_HjtblugL'};\",\"const cloud={url:'http://127.0.0.1:8787',key:'testkey'};\",1);assert t!=s;open('test/www/cloud.html','w',encoding='utf-8').write(t)"
node --check work/new19.js
python3 -c "import json,sys;print(json.dumps({'v':sys.argv[1],'not':'Mesajlaşma ekranı ve ana sayfadaki kaymalar düzeltildi; günaydın–iyi geceler, hayal kumbarası, 2026 yıl hikâyeniz ve mesajlara tepki ♡'},ensure_ascii=False))" "$V" > work/version19.json
cp work/icerik3.json test/www/icerik.json
echo BUILD19_OK $V
