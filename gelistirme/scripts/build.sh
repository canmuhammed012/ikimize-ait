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
python3 -I scripts/live.py build/full.html site/index.html work/scenes >/dev/null
python3 -I scripts/live.py build/full.html out/ikimize-ait.html work/scenes append >/dev/null
python3 -I scripts/patch.py work/orig.html build/stage-test.html http://127.0.0.1:8787 testkey >/dev/null
python3 -I scripts/content.py build/stage-test.html build/cloud-test6.html build/bank.json >/dev/null
python3 -I scripts/extras.py build/cloud-test6.html build/cloud-test7.html >/dev/null
python3 -I scripts/polish.py build/cloud-test7.html build/cloud-test8.html >/dev/null
python3 -I scripts/night.py build/cloud-test8.html build/cloud-test9.html >/dev/null
python3 -I scripts/waiting.py build/cloud-test9.html build/cloud-test10.html >/dev/null
python3 -I scripts/bond.py build/cloud-test10.html build/cloud-test11.html >/dev/null
python3 -I scripts/seen.py build/cloud-test11.html build/cloud-test.html >/dev/null
python3 -I scripts/live.py build/cloud-test.html test/www/cloud.html work/scenes >/dev/null
cp out/ikimize-ait.html test/www/fixed.html; cp site/index.html test/www/live.html; cp build/bank.json site/icerik.json; cp /tmp/npmx/node_modules/gsap/dist/gsap.min.js site/gsap.min.js; cp site/gsap.min.js site/sw.js test/www/
python3 -I -c "
s=open('/home/claude/site/index.html',encoding='utf-8').read()
open('/home/claude/work/app.js','w',encoding='utf-8').write(s[s.rindex('<script>')+8:s.rindex('</script>')])"
node --check work/app.js && echo BUILD_OK $(wc -c < site/index.html)
