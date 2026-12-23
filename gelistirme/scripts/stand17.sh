#!/bin/bash
# Yerel test standını ayağa kaldırır: Postgres (5544), shim (8787), statik site (8765).
cd /home/claude/ia
pg_isready -q -h 127.0.0.1 -p 5544 || su postgres -c "/usr/lib/postgresql/16/bin/pg_ctl -D /tmp/pg/data -o '-p 5544 -c listen_addresses=127.0.0.1 -c unix_socket_directories=/tmp/pg -c timezone=UTC' -l /tmp/pg/log -w start" >/dev/null
pgrep -f "gelistirme/shim.py" >/dev/null || (nohup python3 gelistirme/shim.py 8787 >/tmp/shim.log 2>&1 &)
pgrep -f "http.server 8765" >/dev/null || (cd test/www && nohup python3 -m http.server 8765 --bind 127.0.0.1 >/tmp/http.log 2>&1 &)
sleep 1.5; pg_isready -h 127.0.0.1 -p 5544
