"""The day they count from, and pictures in file storage (rules exercised through the gateway stand-in)."""
import json, subprocess, urllib.request, uuid, base64
BASE='http://127.0.0.1:8787'
fails=0
def http(method, path, body=None, token=None, kind='application/json'):
    headers={'apikey':'k'}
    if kind: headers['Content-Type']=kind
    if token: headers['Authorization']='Bearer '+token
    data=body if isinstance(body,(bytes,type(None))) else json.dumps(body).encode()
    req=urllib.request.Request(BASE+path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            raw=r.read(); ct=r.headers.get('Content-Type','')
            return r.status, (json.loads(raw) if raw and 'json' in ct else raw)
    except urllib.error.HTTPError as e:
        raw=e.read()
        try: return e.code, json.loads(raw)
        except Exception: return e.code, raw
def call(fn, token, **args): return http('POST','/rest/v1/rpc/'+fn, args, token)
def q(text):
    out=subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','postgres','-d','ia','-AtXq','-v','ON_ERROR_STOP=1','-f','-'],input=text,capture_output=True,text=True)
    assert out.returncode==0, out.stderr
    return out.stdout.strip()
def check(name, ok, extra=''):
    global fails
    if not ok: fails+=1
    print(('PASS ' if ok else 'FAIL ')+name+((' — '+str(extra)[:300]) if not ok else ''))
def user(email):
    s,j=http('POST','/auth/v1/signup',{'email':email,'password':'test-parola-1'}); assert s==200, j
    return j['access_token']
JPEG=base64.b64decode('/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA=')
def put(token, space, ext='jpg', kind='image/jpeg', body=JPEG, name=None):
    path=name or f'{space}/{uuid.uuid4()}.{ext}'
    s,j=http('POST','/storage/v1/object/ia-media/'+path, body, token, kind)
    return s,j,path
def get(token, path): return http('GET','/storage/v1/object/authenticated/ia-media/'+path, None, token, None)

q("truncate public.ia_spaces cascade; truncate auth.users cascade; truncate storage.objects; truncate public.ia_push, public.ia_notified")
q("create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select (now() at time zone 'Europe/Istanbul')::date $$")
a,b,c=user('sa@test.local'),user('sb@test.local'),user('sc@test.local')
s,j=call('ia_create',a); code=j['invite']; call('ia_join',b,p_code=code); call('ia_create',c)
space=q("select m.space_id from public.ia_members m join auth.users u on u.id=m.user_id where u.email='sa@test.local'")
other=q("select m.space_id from public.ia_members m join auth.users u on u.id=m.user_id where u.email='sc@test.local'")
today=call('ia_journal',a)[1]['today']

# ---- the day they count from
s,j=call('ia_status',a); check('no day set at first', s==200 and j['since'] is None, j)
s,j=call('ia_set_since',a,p_day='2031-01-01'); check('a day in the future is refused', s==400 and 'ileri' in j['message'], j)
s,j=call('ia_set_since',a,p_day='2024-02-30'); check('a day that does not exist is refused', s==400 and 'Geçersiz' in j['message'], j)
s,j=call('ia_set_since',a,p_day='14 Şubat'); check('free text is refused', s==400, j)
s,j=call('ia_set_since',a,p_day='2024-02-14'); check('the day is saved', s==200 and j['since']=='2024-02-14', j)
s,j=call('ia_journal',b); check('the partner sees it with the journal', j['since']=='2024-02-14', j.get('since'))
s,j=call('ia_set_since',b,p_day='2023-11-05'); check('either of them can correct it', j['since']=='2023-11-05', j)
s,j=call('ia_status',c); check("another journal's day is its own", j['since'] is None, j)
s,j=call('ia_set_since',None,p_day='2024-02-14'); check('signed-out caller cannot set it', s==401, j)
s,j=call('ia_special_plan',a); check('morning planner is server-only', s==401, j)

def devices():
    q("delete from public.ia_push; insert into public.ia_push(endpoint,user_id,p256dh,auth) select 'https://push.test/'||u.email, u.id, 'p', 'a' from auth.users u where u.email in ('sa@test.local','sb@test.local')")
def plan(day, since):
    q(f"create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select date '{day}' $$; update public.ia_spaces set since = {('date '+repr(since)) if since else 'null'} where id='{space}'; delete from public.ia_notified where kind='special'")
    return json.loads(q("select public.ia_special_plan()"))
devices()
p=plan('2026-11-05','2023-11-05'); check('third anniversary: both are told, in those words', len(p)==2 and p[0]['body']=='Bugün 3. yıl dönümünüz. İyi ki ♡' and p[0]['tag']=='special', p)
check('nobody is told twice the same day', json.loads(q("select public.ia_special_plan()"))==[])
p=plan('2026-11-06','2023-11-05'); check('the day after: silence', p==[], p)
p=plan('2027-02-28','2024-02-29'); check('29 February is kept on 28 February in a short year', len(p)==2 and '3. yıl' in p[0]['body'], p)
p=plan('2028-02-29','2024-02-29'); check('and on 29 February in a leap year', len(p)==2 and '4. yıl' in p[0]['body'], p)
p=plan('2028-02-28','2024-02-29'); check('but not a day early in a leap year', p==[], p)
p=plan('2024-05-24','2024-02-14'); check('hundredth day together', len(p)==2 and p[0]['body']=='Bugün birlikte 100. gününüz ♡', p)
p=plan('2024-05-25','2024-02-14'); check('101st day: silence', p==[], p)
p=plan('2024-02-14','2024-02-14'); check('the very first day: silence', p==[], p)
p=plan('2026-11-05',None); check('no day set: silence', p==[], p)
q("delete from public.ia_push where user_id=(select id from auth.users where email='sb@test.local')")
p=plan('2026-11-05','2023-11-05'); check('only people with a device are in the round', len(p)==1, p)
# ---- profile and birthdays
devices()
q("create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select (now() at time zone 'Europe/Istanbul')::date $$")
s,j=call('ia_profile_set',a,p_name='  Yaso  ',p_birthday='1990-03-14'); check('name and birthday are saved', s==200 and j['name']=='Yaso' and j['birthday']=='1990-03-14', j)
s,j=call('ia_status',b); check('the partner sees them', j['partner']=={'name':'Yaso','birthday':'1990-03-14'} and j['name']=='' and j['birthday'] is None, j)
s,j=call('ia_profile_set',a,p_name='x'*41,p_birthday=''); check('an over-long name is refused', s==400, j)
s,j=call('ia_profile_set',a,p_name='Yaso',p_birthday='2999-01-01'); check('a birthday in the future is refused', s==400, j)
s,j=call('ia_profile_set',a,p_name='Yaso',p_birthday='1990-02-30'); check('a birthday that does not exist is refused', s==400, j)
s,j=call('ia_status',c); check('a person alone in a journal has no partner entry', j['partner'] is None, j)
def bplan(day):
    q(f"create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select date '{day}' $$; update public.ia_spaces set since=null; delete from public.ia_notified")
    return json.loads(q("select public.ia_special_plan()"))
p=bplan('2027-03-07'); check('a week before: the partner (and only the partner) is told', len(p)==1 and p[0]['body']=='Partnerinin doğum gününe bir hafta kaldı 🎁' and p[0]['targets'][0]['endpoint'].endswith('sb@test.local') and p[0]['tag']=='birthday', p)
check('once', json.loads(q("select public.ia_special_plan()"))==[])
p=bplan('2027-03-13'); check('the day before', len(p)==1 and p[0]['body']=='Yarın partnerinin doğum günü 🎁', p)
p=bplan('2027-03-14'); check('on the day', len(p)==1 and p[0]['body']=='Bugün partnerinin doğum günü 🎂', p)
p=bplan('2027-03-10'); check('other days: silence', p==[], p)
q("update public.ia_members set birthday = date '1992-02-29' where user_id=(select id from auth.users where email='sa@test.local')")
p=bplan('2027-02-28'); check('a 29 February birthday is kept on 28 February in a short year', len(p)==1 and 'Bugün' in p[0]['body'], p)
p=bplan('2028-02-22'); check('and counted to 29 February in a leap year', len(p)==1 and 'bir hafta' in p[0]['body'], p)
q("update public.ia_spaces set since = date '2024-03-14' where id='%s'; update public.ia_members set birthday = date '1990-03-14' where user_id=(select id from auth.users where email='sa@test.local'); delete from public.ia_notified; create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select date '2027-03-14' $$" % space)
p=json.loads(q("select public.ia_special_plan()")); check('anniversary and birthday on one day are both delivered', sorted(x['tag'] for x in p)==['birthday','special','special'], p)
q("create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select (now() at time zone 'Europe/Istanbul')::date $$")

# ---- the bell
q("delete from public.ia_inbox; delete from public.ia_notified; delete from public.ia_push")
s,j=call('ia_inbox',b); check('an empty list to begin with', s==200 and j=={'unread':0,'items':[]}, j)
q("select public.ia_push_plan((select id from auth.users where email='sa@test.local'), 'note')")
s,j=call('ia_inbox',b); check('what the partner did lands in the list even with no device registered', j['unread']==1 and j['items'][0]['kind']=='note' and j['items'][0]['body']=='Partnerin sana küçük bir not bıraktı ♡' and j['items'][0]['read'] is False and j['items'][0]['at'].endswith('Z'), j)
s,j=call('ia_inbox',a); check('the sender gets nothing in their own list', j['unread']==0, j)
s,j=call('ia_journal',b); check('the journal carries the unread count for the badge', j['unread']==1, j.get('unread'))
q("select public.ia_push_plan((select id from auth.users where email='sa@test.local'), 'note')")
s,j=call('ia_inbox',b); check('the same kind twice in a day is one entry', len(j['items'])==1, j)
json.loads(q("select public.ia_remind_plan()"))
s,j=call('ia_inbox',b); check('the evening reminder is listed too, newest first', [x['kind'] for x in j['items']]==['remind','note'] and j['unread']==2, j)
s,j=call('ia_inbox_read',b); s,j=call('ia_inbox',b); check('opening the list marks everything seen', j['unread']==0 and all(x['read'] for x in j['items']), j)
s,j=call('ia_inbox',a); check("which does not touch the partner's list", j['unread']==1 and j['items'][0]['kind']=='remind', j)
s,j=call('ia_inbox',c); check("another journal's member sees only their own", [x['kind'] for x in j['items']]==['remind'], j)
s,j=call('ia_inbox',None); check('signed-out caller gets no list', s==401, j)
q("update public.ia_inbox set created_at = now() - interval '61 days' where kind='note'")
s,j=call('ia_inbox',b); check('entries older than two months are dropped', [x['kind'] for x in j['items']]==['remind'], j)
out=subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','postgres','-d','ia','-c','set role authenticated; select * from public.ia_inbox'],capture_output=True,text=True)
check('the table itself is closed', 'permission denied' in out.stderr, out.stderr)
q("delete from public.ia_inbox; delete from public.ia_notified")

# ---- pictures in file storage
s,j,path=put(a,space); check('a member can add a picture to the journal folder', s==200, j)
s,j=get(a,path); check('and read it back, byte for byte', s==200 and j==JPEG, s)
s,j=get(b,path); check('the partner can read it too', s==200 and j==JPEG, s)
s,j=get(c,path); check('someone from another journal cannot', s==400, j)
s,j=get(None,path); check('signed-out reader cannot', s==400, j)
s,j,_=put(c,space); check("no adding to someone else's folder", s==400 and j['statusCode']=='403', j)
s,j,_=put(None,space); check('signed-out upload refused', s==400, j)
s,j,_=put(a,space,name=f'{space}/../{other}/{uuid.uuid4()}.jpg'); check('no walking out of the folder', s==400, j)
s,j,_=put(a,space,name=f'{space}/not-a-random-id.jpg'); check('only <id>.<jpg|png|webp> names', s==400, j)
s,j,_=put(a,space,name=f'{space}/{uuid.uuid4()}.html',kind='image/jpeg'); check('no other file types by name', s==400, j)
s,j,_=put(a,space,kind='text/html',body=b'<script>'); check('no other file types by content type', s==415, j)
s,j,_=put(a,space,name=path); check('an existing file cannot be overwritten', s==400 and j['statusCode']=='409', j)

rec=lambda rid,kind='photo',person='self',**x: dict(id=rid,kind=kind,day=today,person=person,**x)
s,j=call('ia_put',a,p_record=rec(today+'/self/photo',caption='k'),p_blob='store:'+path); check('a record can point at the stored picture', s==200 and j['stored'] and j['record']['hasBlob'] and j['record']['blobRev'], j)
s,j=call('ia_blob',b,p_id=today+'/self/photo'); check('the page is told where the picture is', j=='store:'+path, j)
s,j=call('ia_put',b,p_record=rec('x1',person='partner'),p_blob='store:'+path); check('one stored picture cannot serve two records', s==400, j)
s,j=call('ia_put',a,p_record=rec('x2'),p_blob=f'store:{space}/{uuid.uuid4()}.jpg'); check('a record cannot point at a file that is not there', s==400, j)
s,j,cpath=put(c,other)
s,j=call('ia_put',a,p_record=rec('x3'),p_blob='store:'+cpath); check("nor at another journal's file", s==400, j)
s,j=call('ia_put',a,p_record=rec('legacy'),p_blob='data:image/jpeg;base64,'+base64.b64encode(JPEG).decode()); check('an older page can still send the picture inside the record', s==200 and j['stored'], j)
s,j=call('ia_blob',a,p_id='legacy'); check('and gets it back the old way', isinstance(j,str) and j.startswith('data:image/jpeg'), j)
s,j,mpath=put(b,space)
s,j=call('ia_blob_move',b,p_id='legacy',p_path=mpath); check('a page can move an older picture into storage', s==200 and j is True, j)
s,j=call('ia_blob',a,p_id='legacy'); check('after the move the record points at storage', j=='store:'+mpath, j)
check('and the copy inside the row is gone', q("select blob is null and path is not null from public.ia_records where id='legacy'")=='t')
s,j=call('ia_blob_move',b,p_id='legacy',p_path=mpath); check('moving twice does nothing', j is False, j)
s,j=call('ia_blob_move',c,p_id='legacy',p_path=cpath); check('an outsider cannot move it', j is False, j)

# replacing a picture, deleting a record → files nobody points at
s,j,path2=put(a,space)
s,j=call('ia_put',a,p_record=rec(today+'/self/photo',caption='yeni'),p_blob='store:'+path2); check('replacing the picture bumps its revision', s==200 and j['record']['blobRev']==j['record']['rev'], j)
s,j=call('ia_delete',a,p_id='legacy'); check('deleting the record lets go of its file', j['deleted'] and q("select count(*) from public.ia_records where path is not null and id='legacy'")=='0', j)
q("update storage.objects set created_at = now() - interval '3 hours'")
orph=json.loads(q("select public.ia_store_orphans()"))
check('sweep list: the replaced, the deleted and the never-attached picture, not the live ones', sorted(orph)==sorted([path,mpath,cpath]) and path2 not in orph, orph)
s,j,fresh=put(a,space)
check('a file uploaded a moment ago is not swept (its record may be on the way)', fresh not in json.loads(q("select public.ia_store_orphans()")))
s,j=call('ia_store_orphans',a); check('sweep list is server-only', s==401, j)

# sealed capsule: the picture stays sealed too
s,j,cap=put(a,space)
tomorrow=q("select to_char(public.ia_today()+1,'YYYY-MM-DD')")
s,j=call('ia_put',a,p_record=rec('capsule-1',kind='capsule',release=tomorrow,note='gizli',opened=False),p_blob='store:'+cap); check('capsule with a stored picture is saved', s==200 and j['stored'], j)
s,j=get(b,cap); check('the receiver cannot fetch the capsule picture before its day', s==400, s)
s,j=call('ia_blob',b,p_id='capsule-1'); check('nor learn where it is', j is None, j)
s,j=get(a,cap); check('the sender still can', s==200, s)
q(f"create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select date '{tomorrow}' $$")
s,j=get(b,cap); check('on its day the receiver can', s==200 and j==JPEG, s)
q("create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select (now() at time zone 'Europe/Istanbul')::date $$")

# room
q(f"update storage.objects set metadata = jsonb_build_object('size', 900000000) where name='{path2}'")
s,j,_=put(a,space); check('a full journal folder takes no more files', s==400 and j['statusCode']=='403', j)
s,j,_=put(c,other); check("which does not stop another journal", s==200, j)
out=subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','postgres','-d','ia','-c',"set role authenticated; delete from storage.objects"],capture_output=True,text=True)
check('members cannot delete files directly', 'DELETE 0' in out.stdout, out.stdout+out.stderr)
out=subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','postgres','-d','ia','-c',"set role authenticated; update storage.objects set name='x'"],capture_output=True,text=True)
check('nor rename or overwrite them', 'UPDATE 0' in out.stdout, out.stdout+out.stderr)
q("truncate public.ia_spaces cascade; truncate auth.users cascade; truncate storage.objects; truncate public.ia_push, public.ia_notified")
print('ALL PASSED' if not fails else f'{fails} FAILURES')
