"""Local stand-in for the Supabase gateway (REST + Auth), for tests only.

/rest/v1/rpc/<fn>  calls public.<fn> with named arguments, as `authenticated`
                   when the bearer token is one this shim issued, else as `anon`.
/auth/v1/...       a tiny imitation of sign-up, sign-in, refresh and logout.
/__sql             raw SQL as the owner, so a test can move the server's day.
"""
import json, re, sys, secrets, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import psycopg2
from psycopg2.extras import Json

DSN = "host=127.0.0.1 port=5544 user=postgres dbname=ia"
access, refresh = {}, {}      # token -> user id
recovery, allowed = set(), set()   # addresses with an open recovery link; addresses the mailer accepts
SENT = []
TTL = [3600]                  # seconds an access token lives; tests may shorten it


def session(user_id, email):
    a, r = 'acc-' + secrets.token_hex(16), 'ref-' + secrets.token_hex(16)
    access[a] = (user_id, time.time() + TTL[0])
    refresh[r] = (user_id, email)
    return {'access_token': a, 'token_type': 'bearer', 'expires_in': TTL[0], 'expires_at': int(time.time()) + TTL[0],
            'refresh_token': r, 'user': {'id': user_id, 'email': email}}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', 'content-type, apikey, authorization, x-upsert, cache-control')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')

    def reply(self, status, payload=None):
        body = b'' if payload is None else b'null' if payload == 'NULL-MARK' else json.dumps(payload).encode()
        self.send_response(status)
        self.cors()
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.end_headers()

    def do_GET(self):
        self.do_POST()

    def do_PUT(self):
        self.do_POST()

    def do_DELETE(self):
        self.do_POST()

    def raw_reply(self, status, body, kind):
        self.send_response(status)
        self.cors()
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        url = urlparse(self.path)
        conn = psycopg2.connect(DSN)
        conn.autocommit = True
        try:
            cur = conn.cursor()
            if url.path == '/__sql':
                cur.execute(raw.decode())
                return self.reply(200, {'ok': True})
            if url.path == '/__q':            # tests: one value back
                cur.execute(raw.decode())
                return self.reply(200, {'value': cur.fetchone()[0]})
            if url.path == '/__ttl':
                TTL[0] = int(raw)
                return self.reply(200, {'ok': True})
            if url.path == '/__recover':      # what following the link in a recovery mail gives the browser
                email = raw.decode().lower()
                if email not in recovery:
                    return self.reply(404, {'msg': 'no recovery asked'})
                recovery.discard(email)
                cur.execute('select id from auth.users where email = %s', (email,))
                return self.reply(200, session(cur.fetchone()[0], email))
            if url.path == '/__mail':         # tests: which addresses the mailer may write to (empty = any)
                allowed.clear(); allowed.update(x for x in raw.decode().lower().split(',') if x)
                return self.reply(200, {'ok': True})
            if not self.headers.get('apikey'):
                return self.reply(401, {'message': 'No API key found in request'})
            bearer = (self.headers.get('Authorization') or '').removeprefix('Bearer ')
            if url.path == '/functions/v1/ia-notify':   # stand-in for the notifier: plan only, nothing is pushed
                data = json.loads(raw or b'{}')
                known = access.get(bearer)
                if not known:
                    return self.reply(401, {'error': 'auth'})
                if data.get('action') == 'key':
                    return self.reply(200, {'publicKey': 'BCjnMAyF5h5QvR1d9WxTVZXQd7pQ2W3oM7mTqXnS5GQ0VxV9b1fR1cJ5uZr6R6bqv2z1sG3Q4mY0Q8cZ4H2wQkE'})
                cur.execute('select public.ia_push_plan(%s, %s)', (known[0], data.get('kind', '')))
                plan = cur.fetchone()[0]
                SENT.append(plan)
                if not plan.get('send'):
                    return self.reply(200, {'sent': 0, 'why': plan.get('why')})
                return self.reply(200, {'sent': len(plan['targets']), 'devices': len(plan['targets'])})
            if url.path == '/__sent':
                return self.reply(200, SENT[-20:])
            if url.path.startswith('/auth/v1/'):
                data = json.loads(raw or b'{}')
                what = url.path[len('/auth/v1/'):]
                grant = parse_qs(url.query).get('grant_type', [''])[0]
                if what == 'signup':
                    if len(data.get('password', '')) < 6:
                        return self.reply(422, {'code': 422, 'error_code': 'weak_password', 'msg': 'Password should be at least 6 characters.'})
                    cur.execute('select 1 from auth.users where email = %s', (data['email'].lower(),))
                    if cur.fetchone():
                        return self.reply(422, {'code': 422, 'error_code': 'user_already_exists', 'msg': 'User already registered'})
                    cur.execute('insert into auth.users(email, password) values (%s, %s) returning id', (data['email'].lower(), data['password']))
                    return self.reply(200, session(cur.fetchone()[0], data['email'].lower()))
                if what == 'token' and grant == 'password':
                    cur.execute('select id from auth.users where email = %s and password = %s', (data.get('email', '').lower(), data.get('password', '')))
                    row = cur.fetchone()
                    if not row:
                        return self.reply(400, {'code': 400, 'error_code': 'invalid_credentials', 'msg': 'Invalid login credentials'})
                    return self.reply(200, session(row[0], data['email'].lower()))
                if what == 'token' and grant == 'refresh_token':
                    known = refresh.pop(data.get('refresh_token', ''), None)
                    if not known:
                        return self.reply(400, {'code': 400, 'error_code': 'validation_failed', 'msg': 'Refresh token is not valid'})
                    return self.reply(200, session(*known))
                if what == 'recover':
                    email = data.get('email', '').lower()
                    if allowed and email not in allowed:
                        return self.reply(400, {'code': 400, 'error_code': 'email_address_not_authorized', 'msg': 'Email address not authorized'})
                    cur.execute('select 1 from auth.users where email = %s', (email,))
                    if cur.fetchone():
                        recovery.add(email)
                    return self.reply(200, {})
                if what == 'user':
                    known = access.get(bearer)
                    if not known or known[1] < time.time():
                        return self.reply(401, {'code': 401, 'error_code': 'bad_jwt', 'msg': 'invalid JWT'})
                    if self.command == 'PUT' and 'email' in data:
                        email = data['email'].lower()
                        if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
                            return self.reply(400, {'code': 400, 'error_code': 'email_address_invalid', 'msg': 'invalid'})
                        cur.execute('select 1 from auth.users where email = %s and id <> %s', (email, known[0]))
                        if cur.fetchone():
                            return self.reply(422, {'code': 422, 'error_code': 'email_exists', 'msg': 'exists'})
                        cur.execute('update auth.users set email = %s where id = %s', (email, known[0]))
                    elif self.command == 'PUT':
                        if len(data.get('password', '')) < 6:
                            return self.reply(422, {'code': 422, 'error_code': 'weak_password', 'msg': 'weak'})
                        cur.execute('update auth.users set password = %s where id = %s', (data['password'], known[0]))
                    cur.execute('select email from auth.users where id = %s', (known[0],))
                    return self.reply(200, {'id': known[0], 'email': cur.fetchone()[0]})
                if what == 'logout':
                    access.pop(bearer, None)
                    return self.reply(204)
                return self.reply(404, {'msg': 'not found'})
            match = re.fullmatch(r'/rest/v1/rpc/(ia_[a-z_]+)', url.path)
            store = re.fullmatch(r'/storage/v1/object/(authenticated/)?ia-media(?:/(.+))?', url.path)
            if not match and not store:
                return self.reply(404, {'message': 'not found'})
            role = 'anon'
            if bearer == 'service-role-test':
                role = 'service_role'
            elif bearer and bearer != self.headers.get('apikey'):
                known = access.get(bearer)
                if not known:
                    return self.reply(401, {'code': 'PGRST301', 'message': 'JWT cryptographic operation failed'})
                if known[1] < time.time():
                    return self.reply(401, {'code': 'PGRST303', 'message': 'JWT expired'})
                role = 'authenticated'
                cur.execute("select set_config('request.jwt.claims', %s, false)", (json.dumps({'sub': known[0]}),))
            if store:
                name = store.group(2)
                cur.execute('set role ' + role)
                try:
                    if self.command == 'POST' and name:
                        kind = self.headers.get('Content-Type', '')
                        if kind not in ('image/jpeg', 'image/png', 'image/webp'):
                            return self.reply(415, {'statusCode': '415', 'error': 'invalid_mime_type', 'message': 'mime type not supported'})
                        if len(raw) > 8388608:
                            return self.reply(413, {'statusCode': '413', 'error': 'Payload too large', 'message': 'The object exceeded the maximum allowed size'})
                        cur.execute("insert into storage.objects(bucket_id, name, owner, metadata, data) values ('ia-media', %s, (nullif(current_setting('request.jwt.claims', true), '')::jsonb->>'sub')::uuid, %s, %s) returning id",
                                    (name, Json({'size': len(raw), 'mimetype': kind}), psycopg2.Binary(raw)))
                        return self.reply(200, {'Key': 'ia-media/' + name, 'Id': cur.fetchone()[0]})
                    if self.command == 'GET' and name:
                        cur.execute("select data, metadata->>'mimetype' from storage.objects where bucket_id = 'ia-media' and name = %s", (name,))
                        row = cur.fetchone()
                        if not row:
                            return self.reply(400, {'statusCode': '404', 'error': 'not_found', 'message': 'Object not found'})
                        return self.raw_reply(200, bytes(row[0]), row[1])
                    if self.command == 'DELETE':
                        names = json.loads(raw or b'{}').get('prefixes', []) if not name else [name]
                        cur.execute("delete from storage.objects where bucket_id = 'ia-media' and name = any(%s) returning name", (names,))
                        return self.reply(200, [{'name': r[0]} for r in cur.fetchall()])
                except psycopg2.Error as error:
                    if error.pgcode == '23505':
                        return self.reply(400, {'statusCode': '409', 'error': 'Duplicate', 'message': 'The resource already exists'})
                    return self.reply(400, {'statusCode': '403', 'error': 'Unauthorized', 'message': 'new row violates row-level security policy'})
                return self.reply(404, {'message': 'not found'})
            args = json.loads(raw or b'{}')
            names = [k for k in args if re.fullmatch(r'p_[a-z0-9]+', k)]
            values = [Json(args[k]) if isinstance(args[k], (dict, list)) else args[k] for k in names]
            cur.execute('set role ' + role)
            cur.execute('select public.%s(%s)' % (match.group(1), ', '.join(f'{k} => %s' for k in names)), values)
            result = cur.fetchone()[0]
            self.reply(200, result if result is not None else 'NULL-MARK')
        except psycopg2.Error as error:
            denied = error.pgcode == '42501'
            self.reply(401 if denied else 400, {'code': error.pgcode, 'message': (error.diag.message_primary or str(error))})
        finally:
            conn.close()


ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), Handler).serve_forever()
