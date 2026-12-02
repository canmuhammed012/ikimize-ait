"""The content set: dealing a day, never repeating, updating from the content file."""
import json, subprocess, sys
sys.path.insert(0, '/home/claude/scripts')
import importlib.util, io, contextlib
BASE='http://127.0.0.1:8787'
import urllib.request
fails=0
def post(path, body, token=None):
    headers={'Content-Type':'application/json','apikey':'k'}
    if token: headers['Authorization']='Bearer '+token
    req=urllib.request.Request(BASE+path, data=json.dumps(body).encode(), headers=headers)
    try:
        with urllib.request.urlopen(req) as r:
            raw=r.read(); return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read())
def call(fn, token, **args): return post('/rest/v1/rpc/'+fn, args, token)
def q(text):
    out=subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','postgres','-d','ia','-AtXq','-v','ON_ERROR_STOP=1','-f','-'],input=text,capture_output=True,text=True)
    assert out.returncode==0, out.stderr
    return out.stdout.strip()
def check(name, ok, extra=''):
    global fails
    if not ok: fails+=1
    print(('PASS ' if ok else 'FAIL ')+name+((' — '+str(extra)) if extra and not ok else ''))
def user(email):
    s,j=post('/auth/v1/signup',{'email':email,'password':'test-parola-1'}); assert s==200, j
    return j['access_token']
def apply(data): return int(q("select public.ia_bank_apply($bank$"+json.dumps(data,ensure_ascii=False)+"$bank$::jsonb)"))

bank=json.load(open('/home/claude/build/bank.json',encoding='utf-8'))
q("truncate public.ia_spaces cascade; truncate auth.users cascade; truncate public.ia_bank, public.ia_days; delete from public.ia_config where key in ('bank','bank_sync'); truncate net._http_response, net.requests")
q("create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select (now() at time zone 'Europe/Istanbul')::date $$")
a,b=user('ba@test.local'),user('bb@test.local')
s,j=call('ia_create',a); code=j['invite']; call('ia_join',b,p_code=code)

s,j=call('ia_journal',a); check('empty set: nothing is dealt, page keeps its own', s==200 and j['days']=={} and j['bank']==0, j)
check('broken file refused', apply({'rev':1,'items':[[1,'quote','x']]})==0)
bad=json.loads(json.dumps(bank)); bad['items'][500][2]=['only','three','parts']
check('file with one malformed quiz refused whole', apply(bad)==0 and q("select count(*) from public.ia_bank")=='0')
dup=json.loads(json.dumps(bank)); dup['items'][3][0]=dup['items'][4][0]
check('file with a repeated id refused', apply(dup)==0)
check('good file applied', apply(bank)==1 and int(q("select count(*) from public.ia_bank"))==len(bank['items']))
check('same revision is not applied twice', apply(bank)==0)

s,j=call('ia_journal',a); today=j['today']; plan=j['days'].get(today)
kinds={r[0]:r[1] for r in bank['items']}
check('today is dealt: one of each kind', bool(plan) and [kinds.get(x) for x in plan]==['quote','question','quizA','quizB','quizK'] and j['bank']==1, j['days'])
s,j2=call('ia_journal',b); check('both partners get the same day', j2['days'].get(today)==plan, j2['days'])
s,j3=call('ia_journal',a); check('the day does not change on reload', j3['days'].get(today)==plan)
s,j=call('ia_bank_get',a); check('signed-in page can fetch the set', s==200 and j['rev']==1 and len(j['items'])==len(bank['items']) and j['items'][0][3] is True, str(j)[:200])
s,j=call('ia_bank_get',None); check('signed-out caller cannot fetch the set', s==401, j)
out=subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','postgres','-d','ia','-c',"set role authenticated; select public.ia_bank_apply('{}'::jsonb)"],capture_output=True,text=True)
check('ia_bank_apply is server-only', 'permission denied' in out.stderr, out.stderr)
for fn,args in (('ia_bank_sync',{}),('ia_pick',{'p_space':'00000000-0000-0000-0000-000000000000','p_kind':'quote'}),('ia_plan_day',{'p_space':'00000000-0000-0000-0000-000000000000','p_day':today})):
    s,j=call(fn,a,**args); check(fn+' is server-only', s in (401,403,404), j)
out=subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','postgres','-d','ia','-c','set role authenticated; select * from public.ia_bank limit 1'],capture_output=True,text=True)
check('content table closed to direct reads', 'permission denied' in out.stderr, out.stderr)

# a year of days
space=q("select space_id from public.ia_members limit 1")
counts={k:sum(1 for r in bank['items'] if r[1]==k) for k in ('quote','question','quizA','quizB','quizK')}
shortest=min(counts.values())
q(f"select public.ia_plan_day('{space}', (date '{today}' + n)) from generate_series(1, {shortest-1}) n")
row=q(f"select count(*), count(distinct quote), count(distinct question), count(distinct quiz_a), count(distinct quiz_b), count(distinct quiz_k) from public.ia_days where space_id='{space}'").split('|')
check(f'{shortest} days in a row without a single repeat', len(set(row))==1 and int(row[0])==shortest, row)
longest=max(counts.values())
q(f"select public.ia_plan_day('{space}', (date '{today}' + n)) from generate_series({shortest}, {longest+20}) n")
row=q(f"select count(distinct quote), count(distinct quiz_b), (select count(*) from public.ia_days where quote is null or quiz_b is null) from public.ia_days where space_id='{space}'").split('|')
check('after the set runs out everything has been seen once and days still get dealt', int(row[0])==counts['quote'] and int(row[1])==counts['quizB'] and row[2]=='0', row)
gap=q(f"select min(b.day-a.day) from public.ia_days a join public.ia_days b on a.space_id=b.space_id and a.quiz_b=b.quiz_b and b.day>a.day where a.space_id='{space}'")
check('a repeat only comes back after the whole set', int(gap)>=counts['quizB'], gap)
other=q("with s as (insert into public.ia_spaces default values returning id) select id from s")
q(f"select public.ia_plan_day('{other}', date '{today}')")
check('another journal gets its own draw', q(f"select count(*) from public.ia_days where space_id='{other}'")=='1')

# a day that began before the set existed keeps the built-in content
c=user('bc@test.local'); call('ia_create',c)
cs=q("select m.space_id from public.ia_members m join auth.users u on u.id=m.user_id where u.email='bc@test.local'")
q(f"delete from public.ia_days where space_id='{cs}'")
q(f"insert into public.ia_entries(space_id, day, person, mood) values ('{cs}', date '{today}', 'self', 'mutlu')")
s,j=call('ia_journal',c); check('a day already under way is left alone', j['days']=={}, j['days'])

# updating from the content file
q("insert into public.ia_config(key,value) values ('bank_sync','{\"url\":\"https://example.test/icerik.json\"}') on conflict (key) do update set value=excluded.value")
check('first run only asks for the file', q("select public.ia_bank_sync()")=='no answer yet' and q("select url from net.requests order by id desc limit 1")=='https://example.test/icerik.json')
newer=json.loads(json.dumps(bank)); newer['rev']=2; removed=newer['items'].pop(10); newer['items'].append([9001,'quote','Yeni eklenen bir söz.'])
rid=q("select value->>'request' from public.ia_config where key='bank_sync'")
q(f"insert into net._http_response(id,status_code,content) values ({rid},200,$f${json.dumps(newer,ensure_ascii=False)}$f$)")
check('next run applies the newer file', q("select public.ia_bank_sync()")=='applied 2')
check('new line is in, removed line is retired but kept for old days', q("select body#>>'{}' from public.ia_bank where id=9001")=='Yeni eklenen bir söz.' and q(f"select active from public.ia_bank where id={removed[0]}")=='f')
rid=q("select value->>'request' from public.ia_config where key='bank_sync'")
q(f"insert into net._http_response(id,status_code,content) values ({rid},200,'<html>not json</html>')")
check('a page that is not the file changes nothing', q("select public.ia_bank_sync()")=='unreadable file' and q("select value->>'rev' from public.ia_config where key='bank'")=='2')
rid=q("select value->>'request' from public.ia_config where key='bank_sync'")
q(f"insert into net._http_response(id,status_code,content) values ({rid},404,'')")
check('a missing file changes nothing', q("select public.ia_bank_sync()")=='status 404')
s,j=call('ia_journal',a); check('page is told the set moved on', j['bank']==2, j['bank'])

q("truncate public.ia_spaces cascade; truncate auth.users cascade; truncate public.ia_bank, public.ia_days; delete from public.ia_config where key in ('bank','bank_sync')")
print('ALL PASSED' if not fails else f'{fails} FAILURES')
