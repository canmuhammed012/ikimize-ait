#!/bin/bash
# Güncelleme 17'yi kurar: site dosyaları + yerel test kopyası. usage: build17.sh <depo kökü>
set -e
cd "$1"
V=$(TZ=Europe/Istanbul date +%Y%m%d%H%M)
python3 gelistirme/scripts/bank17.py work/icerik-rev1.json work/icerik2.json
python3 gelistirme/scripts/r17.py work/orig.html work/new.html work/icerik2.json gelistirme/icerik/sketch.txt gelistirme/icerik/photo.txt $V
python3 -c "
s=open('work/new.html',encoding='utf-8').read();open('work/new.js','w',encoding='utf-8').write(s[s.rindex('<script>')+8:s.rindex('</script>')])
t=s.replace(\"const cloud={url:'https://olobltglmbeazloffydf.supabase.co',key:'sb_publishable_-jKPUHzzcP_a7xQyVh4UMw_HjtblugL'};\",\"const cloud={url:'http://127.0.0.1:8787',key:'testkey'};\",1);assert t!=s;open('test/www/cloud.html','w',encoding='utf-8').write(t)"
node --check work/new.js
python3 -c "import json,sys;print(json.dumps({'v':sys.argv[1],'not':'Mesajlar artık kendi penceresinde (fotoğraf ve sesli mesaj da var), haftanın çift görevi, 10 ruh hâli, renkli kalemler ve bir yıl tekrar etmeyen görevler ♡'},ensure_ascii=False))" "$V" > work/version.json
cp work/icerik2.json test/www/icerik.json
echo BUILD_OK $V
python3 gelistirme/scripts/r18.py work/new.html work/new18.html gelistirme/icerik/hafta-gorevleri.txt
python3 -c "
s=open('work/new18.html',encoding='utf-8').read();open('work/new18.js','w',encoding='utf-8').write(s[s.rindex('<script>')+8:s.rindex('</script>')])
t=s.replace(\"const cloud={url:'https://olobltglmbeazloffydf.supabase.co',key:'sb_publishable_-jKPUHzzcP_a7xQyVh4UMw_HjtblugL'};\",\"const cloud={url:'http://127.0.0.1:8787',key:'testkey'};\",1);assert t!=s;open('test/www/cloud.html','w',encoding='utf-8').write(t)"
node --check work/new18.js && echo BUILD18_OK
