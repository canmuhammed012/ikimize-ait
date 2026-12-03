#!/bin/bash
# Build everything: private single file, hosted site, local test copies.
set -e
cd /home/claude
python3 -I scripts/patch.py work/orig.html build/stage.html >/dev/null
python3 -I scripts/content.py build/stage.html build/full6.html build/bank.json >/dev/null
python3 -I scripts/extras.py build/full6.html build/full7.html >/dev/null
python3 -I scripts/polish.py build/full7.html build/full8.html >/dev/null
python3 -I scripts/night.py build/full8.html build/full9.html >/dev/null
python3 -I scripts/waiting.py build/full9.html build/full10.html >/dev/null
python3 -I scripts/bond.py build/full10.html build/full11.html >/dev/null
python3 -I scripts/seen.py build/full11.html build/full.html >/dev/null
python3 -I scripts/live.py build/full.html build/live-site.html work/scenes >/dev/null
python3 -I scripts/live.py build/full.html build/live-private.html work/scenes append >/dev/null
python3 -I scripts/patch.py work/orig.html build/stage-test.html http://127.0.0.1:8787 testkey >/dev/null
python3 -I scripts/content.py build/stage-test.html build/cloud-test6.html build/bank.json >/dev/null
python3 -I scripts/extras.py build/cloud-test6.html build/cloud-test7.html >/dev/null
python3 -I scripts/polish.py build/cloud-test7.html build/cloud-test8.html >/dev/null
python3 -I scripts/night.py build/cloud-test8.html build/cloud-test9.html >/dev/null
python3 -I scripts/waiting.py build/cloud-test9.html build/cloud-test10.html >/dev/null
python3 -I scripts/bond.py build/cloud-test10.html build/cloud-test11.html >/dev/null
python3 -I scripts/seen.py build/cloud-test11.html build/cloud-test.html >/dev/null
python3 -I scripts/live.py build/cloud-test.html build/live-cloud.html work/scenes >/dev/null
# what Codex changed straight in index.html (kept as a patch), then the rounds made on top of it
APPV=$(TZ=Europe/Istanbul date +%Y%m%d%H%M)
python3 -I -c "import json,sys;print(json.dumps({'v':sys.argv[1],'not':open('scripts/notes.txt',encoding='utf-8').read().strip()[:120]},ensure_ascii=False))" "$APPV" > site/version.json
for name in site private cloud; do
  patch -s --no-backup-if-mismatch -r - build/live-$name.html < work/codex.patch
  python3 -I scripts/flow.py build/live-$name.html build/flow-$name.html >/dev/null
  python3 -I scripts/journey.py build/flow-$name.html build/journey-$name.html >/dev/null
  python3 -I scripts/collection.py build/journey-$name.html build/collection-$name.html >/dev/null
  python3 -I scripts/lock.py build/collection-$name.html build/lock-$name.html >/dev/null
  python3 -I scripts/capsule.py build/lock-$name.html build/capsule-$name.html >/dev/null
  python3 -I scripts/sound.py build/capsule-$name.html build/sound-$name.html >/dev/null
  python3 -I scripts/love.py build/sound-$name.html build/love-$name.html >/dev/null
  python3 -I scripts/save.py build/love-$name.html build/save-$name.html >/dev/null
  python3 -I scripts/surprise.py build/save-$name.html build/surprise-$name.html >/dev/null
  python3 -I scripts/quiz.py build/surprise-$name.html build/quiz-$name.html >/dev/null
  python3 -I scripts/cards.py build/quiz-$name.html build/cards-$name.html >/dev/null
  python3 -I scripts/keep.py build/cards-$name.html build/keep-$name.html >/dev/null
  python3 -I scripts/update.py build/keep-$name.html build/update-$name.html >/dev/null
  python3 -I scripts/more.py build/update-$name.html build/final-$name.html >/dev/null
  sed -i "s/__APP_VERSION__/$APPV/" build/final-$name.html
done
cp build/final-site.html site/index.html; cp build/final-private.html out/ikimize-ait.html; cp build/final-cloud.html test/www/cloud.html
cp out/ikimize-ait.html test/www/fixed.html; cp site/index.html test/www/live.html; cp build/bank.json site/icerik.json; cp /tmp/npmx/node_modules/gsap/dist/gsap.min.js site/gsap.min.js; cp site/gsap.min.js site/sw.js site/version.json test/www/
python3 -I -c "
s=open('/home/claude/site/index.html',encoding='utf-8').read()
open('/home/claude/work/app.js','w',encoding='utf-8').write(s[s.rindex('<script>')+8:s.rindex('</script>')])"
node --check work/app.js && echo BUILD_OK $(wc -c < site/index.html)
