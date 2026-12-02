#!/bin/bash
# Bring the local test stand back up (Postgres, the gateway stand-in, the static server).
pg_isready -q -h 127.0.0.1 -p 5544 || (cd /tmp && su postgres -c "/usr/lib/postgresql/16/bin/pg_ctl -D /tmp/pg/data -o '-p 5544 -c listen_addresses=127.0.0.1 -c unix_socket_directories=/tmp/pg -c timezone=UTC' -l /tmp/pg/log -w start" >/dev/null)
pkill -f "backend/shim.py"; sleep 0.3
(cd /home/claude && nohup python3 backend/shim.py 8787 >/tmp/pg/shim.log 2>&1 &)
pgrep -f "http.server 8765" >/dev/null || (cd /home/claude/test/www && nohup python3 -I -m http.server 8765 --bind 127.0.0.1 >/dev/null 2>&1 &)
sleep 1
pg_isready -h 127.0.0.1 -p 5544
