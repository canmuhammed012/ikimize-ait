#!/bin/bash
# Every front-end suite, each on a fresh local stand where it needs one. usage: runall.sh [names...]
cd /home/claude/test
export NODE_PATH=/opt/npm-tools/node_modules
up(){ (pg_isready -q -h 127.0.0.1 -p 5544 && curl -s -o /dev/null http://127.0.0.1:8765/cloud.html && curl -s -o /dev/null -X POST http://127.0.0.1:8787/__q -d 'select 1') || { (/home/claude/scripts/up.sh >/tmp/up.log 2>&1 </dev/null &); sleep 7; }; }
list=${@:-"t2 t6a t6b t8 t10 t11 t12 t13 t14 t15 t16 t17 t18 t19 t20 t21 t22 t23 t24 t25"}
for t in $list; do
  up
  case $t in
    t6a) cmd="t6.js live 390 780";; t6b) cmd="t6.js live 768 1024";;
    t12|t13|t14|t15|t16|t17|t18|t19|t20|t21|t22|t23|t24|t25) timeout 280 node ../scripts/tour.js /home/claude/tour >/dev/null 2>&1; up; cmd="$t.js";;
    *) cmd="$t.js";;
  esac
  [ -f ../scripts/${cmd%% *} ] || continue
  echo "== $t"; timeout 400 node ../scripts/$cmd 2>&1 | grep "FAIL\|CRASH\|ALL PASSED\|FAILURES" | cut -c1-300 | head -8
done
