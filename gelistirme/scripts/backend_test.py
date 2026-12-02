import json, urllib.request, subprocess, datetime
BASE='http://127.0.0.1:8787'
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
def sql(text): urllib.request.urlopen(urllib.request.Request(BASE+'/__sql', data=text.encode())).read()
def check(name, ok, extra=''):
    global fails
    if not ok: fails+=1
    print(('PASS ' if ok else 'FAIL ')+name+((' — '+str(extra)) if extra and not ok else ''))
def shift(n):
    sql("create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select (now() at time zone 'Europe/Istanbul')::date + %d $$" % n)
def user(email):
    s,j=post('/auth/v1/signup',{'email':email,'password':'test-parola-1'}); assert s==200, j
    return j['access_token']

sql('truncate public.ia_spaces cascade; truncate auth.users cascade')
shift(0)
a,b,c,d=[user(x+'@test.local') for x in 'abcd']

s,j=call('ia_status',None); check('signed-out caller cannot even ask status', s==401, j)
s,j=call('ia_journal',None); check('signed-out caller cannot read', s==401, j)
s,j=call('ia_create',None); check('signed-out caller cannot create', s==401, j)
s,j=call('ia_status','acc-uydurma'); check('forged token rejected', s==401, j)
s,j=call('ia_member',a); check('internal ia_member not callable', s in (401,404), j)
for t in ('ia_entries','ia_members','ia_records','ia_spaces'):
    out=subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','postgres','-d','ia','-c','set role authenticated; select * from '+t],capture_output=True,text=True)
    check(t+' closed to signed-in role', 'permission denied' in out.stderr, out.stderr)

s,j=call('ia_status',a); check('new account is in no journal', s==200 and j=={'member':False}, j)
s,j=call('ia_journal',a); check('no journal → no data', s==400 and 'bağlı değilsin' in j['message'], j)
s,j=call('ia_put',a,p_record={'id':'x','kind':'star','day':'2026-01-01','person':'self'}); check('no journal → no writes', s==400, j)
s,j=call('ia_create',a); code=j.get('invite'); check('create → Tilki + 12-char code', s==200 and j['member'] and j['person']=='self' and not j['together'] and len(code)==12 and code.isalnum(), j)
s,j2=call('ia_create',a); check('create twice is harmless', j2['invite']==code, j2)
s,j=call('ia_join',b,p_code='YANLISKOD123'); check('wrong code rejected', s==400 and 'geçersiz' in j['message'], j)
s,j=call('ia_join',a,p_code=code); check('creator cannot join own journal', s==400 and 'Zaten' in j['message'], j)
pretty=code[:4].lower()+'-'+code[4:8]+' '+code[8:]
s,j=call('ia_join',b,p_code=pretty); check('join with spaced/lowercase code → Tavşan', s==200 and j['person']=='partner' and j['together'] and j['invite'] is None, j)
s,j=call('ia_status',a); check('creator sees pair complete, code gone', j['together'] and j['invite'] is None, j)
s,j=call('ia_join',c,p_code=code); check('spent code cannot be reused', s==400, j)
s,j=call('ia_create',c); code2=j['invite']; check('second journal is separate', j['person']=='self' and code2!=code, j)

s,j=call('ia_journal',a); today=j['today']; check('empty journal', j['rows']==[] and j['person']=='self', j)
call('ia_save',a,p_day=today,p_field='mood',p_value=' mutlu ')
s,j=call('ia_save',a,p_day=today,p_field='mood',p_value='kızgın'); check('bad mood rejected', s==400)
s,j=call('ia_save',a,p_day='2020-01-01',p_field='mood',p_value='mutlu'); check('other day rejected', s==400 and 'Gün değişti' in j['message'], j)
call('ia_save',a,p_day=today,p_field='answer',p_value='Tilkinin cevabı')
s,j=call('ia_save',a,p_day=today,p_field='answer',p_value='x'*601); check('too long answer rejected', s==400)
call('ia_save',a,p_day=today,p_field='choice',p_value='0123')
s,j=call('ia_save',a,p_day=today,p_field='choice',p_value='3210'); check('quiz cannot be re-answered', j['rows'][0]['choice']=='0123', j)
call('ia_save',a,p_day=today,p_field='note',p_value='Not')
s,j=call('ia_journal',b); row=j['rows'][0]
check('partner sees mood+note, answer/quiz locked', row['mood']=='mutlu' and row['note']=='Not' and row['answer']=='' and row['hasAnswer'] and row['choice']=='' and row['hasQuiz'] and not row['mine'], row)
s,j=call('ia_journal',c); check('other journal sees nothing', j['rows']==[], j)
s,j=call('ia_save',b,p_day=today,p_field='answer',p_value='Tavşanın cevabı')
other=[r for r in j['rows'] if not r['mine']][0]; check('answer unlocks after answering', other['answer']=='Tilkinin cevabı' and other['choice']=='', other)
s,j=call('ia_save',b,p_day=today,p_field='choice',p_value='012')
other=[r for r in j['rows'] if not r['mine']][0]; mine=[r for r in j['rows'] if r['mine']][0]
check('quiz unlocks after quiz; legacy flag', other['choice']=='0123' and mine['legacyQuiz'] and not other['legacyQuiz'], j)

s,j=call('ia_save',a,p_day=today,p_field='song',p_value='https://evil.example/youtube.com/watch'); check('non-YouTube/Spotify link rejected', s==400 and 'YouTube' in j['message'], j)
s,j=call('ia_save',a,p_day=today,p_field='song',p_value='javascript:alert(1)'); check('script link rejected', s==400, j)
s,j=call('ia_save',a,p_day=today,p_field='song',p_value='https://open.spotify.com/track/4uLU6hMCjMI75M1A2tKUQC?si=x'); check('song saved', s==200 and [r for r in j['rows'] if r['mine']][0]['song'].startswith('https://open.spotify.com/track/'), j)
s,j=call('ia_journal',b); check('partner sees the song', [r for r in j['rows'] if not r['mine']][0]['song'].startswith('https://open.spotify.com/'), j)
s,j=call('ia_status',a); check('reminder on by default', j['remind'] is True, j)
s,j=call('ia_set_remind',a,p_on=False); check('reminder switched off', j['remind'] is False, j)
s,j=call('ia_status',b); check("switching it off does not touch the partner's", j['remind'] is True, j)
s,j=call('ia_set_remind',a,p_on=True)
s,j=call('ia_remind_plan',a); check('evening planner is server-only', s==401, j)
s,j=call('ia_cron_ok',a,p_secret='x'); check('scheduler check is server-only', s==401, j)
BLOB='data:image/jpeg;base64,'+'QUJD'*50
rec={'id':today+'/self/photo','kind':'photo','day':today,'person':'self','caption':'ilk'}
s,j=call('ia_put',a,p_record=rec,p_blob=BLOB); check('photo stored', s==200 and j['stored'] and j['record']['hasBlob'] and j['record']['rev']==1, j)
s,j=call('ia_pull',b,p_since=0); check('partner pulls photo', j['rev']==1 and len(j['records'])==1 and j['records'][0]['data']['caption']=='ilk', j)
s,x=call('ia_blob',b,p_id=rec['id']); check('partner fetches blob', x==BLOB)
s,j=call('ia_pull',c,p_since=0); check('other journal pulls nothing', j['records']==[] and j['rev']==0, j)
s,x=call('ia_blob',c,p_id=rec['id']); check('other journal cannot fetch the photo', x is None, x)
s,j=call('ia_delete',c,p_id=rec['id']); check('other journal cannot delete it', j['deleted'] is False, j)
s,j=call('ia_put',c,p_record={**rec,'caption':'saldırı'}); 
s,j=call('ia_pull',a,p_since=0); check('other journal cannot overwrite it', [r['data']['caption'] for r in j['records']]==['ilk'], j)
s,j=call('ia_put',b,p_record={**rec,'caption':'yeni'}); check('caption edit keeps blob', j['record']['hasBlob'] and j['record']['blobRev']==1 and j['record']['data']['caption']=='yeni', j)
s,j=call('ia_put',a,p_record={**rec,'caption':'x'},p_keep=True); check('keep leaves existing', j['stored'] is False and j['record']['data']['caption']=='yeni', j)
s,j=call('ia_put',a,p_record=rec,p_blob='data:text/html;base64,AAAA'); check('non-image blob rejected', s==400)
s,j=call('ia_put',a,p_record={'id':'plan/'+today+'/0','kind':'plan','day':today,'title':'t','photoId':''}); check('plan without person accepted', s==200 and j['stored'], j)
s,j=call('ia_delete',b,p_id=rec['id']); check('delete', j['deleted'], j)
s,x=call('ia_blob',a,p_id=rec['id']); check('blob gone', x is None)

tomorrow=(datetime.date.fromisoformat(today)+datetime.timedelta(days=1)).isoformat()
cap={'id':'capsule/'+'a'*36,'kind':'capsule','day':today,'person':'self','release':tomorrow,'note':'gizli not','opened':False}
s,j=call('ia_put',a,p_record={**cap,'release':today}); check('capsule must release later', s==400, j)
s,j=call('ia_put',b,p_record=cap); check('cannot write a capsule as the other person', s==400, j)
s,j=call('ia_put',a,p_record=cap,p_blob=BLOB); check('capsule sealed', s==200 and j['record']['data']['note']=='gizli not', j)
s,j=call('ia_pull',b,p_since=0); cc=[r for r in j['records'] if r['id']==cap['id']][0]
check('receiver sees a sealed stub only', cc['data'].get('sealed') is True and 'note' not in cc['data'] and cc['hasBlob'] is False and 'gizli' not in json.dumps(j), cc)
s,x=call('ia_blob',b,p_id=cap['id']); check('receiver cannot fetch capsule photo early', x is None)
s,j=call('ia_put',b,p_record={**cap,'opened':True}); check('receiver cannot open early', s==400 and 'henüz' in j['message'], j)
s,j=call('ia_delete',b,p_id=cap['id']); check('receiver cannot delete capsule', s==400, j)
shift(1)
s,j=call('ia_put',b,p_record={**cap,'sealed':True,'opened':True,'note':'değiştirildi'})
check('receiver opens when due; note untouched', s==200 and j['record']['data']['opened'] is True and j['record']['data']['note']=='gizli not' and j['record']['hasBlob'], j)
s,j=call('ia_put',a,p_record={**cap,'opened':False,'release':'2099-01-01'}); check('sender cannot un-open or re-date', j['record']['data']['opened'] is True and j['record']['data']['release']==tomorrow, j)
shift(0)
sql('truncate public.ia_spaces cascade; truncate auth.users cascade')
print('FAILURES: %d'%fails if fails else 'ALL PASSED')
