"""Güncelleme 17 testleri: yerel test sunucusunda (shim + Postgres) iki kişilik bir günlükle."""
import json, sys, time, urllib.request
from playwright.sync_api import sync_playwright

SITE = 'http://gunluk.example:8765/' + (sys.argv[1] if len(sys.argv) > 1 else 'cloud.html')
OUT = '/home/claude/ia/test/shots'
fails = 0


def check(name, ok, extra=''):
    global fails
    if not ok:
        fails += 1
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok or not extra else ' — ' + str(extra)[:400]))


def post(path, body):
    req = urllib.request.Request('http://127.0.0.1:8787' + path, data=body.encode(), method='POST')
    return json.loads(urllib.request.urlopen(req).read() or b'null')


def q(sql):
    return post('/__q', sql)['value']


post('/__sql', "truncate public.ia_spaces cascade; truncate auth.users cascade; truncate public.ia_push, public.ia_notified, public.ia_days, public.ia_inbox, public.ia_messages")

import os
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--host-resolver-rules=MAP gunluk.example 127.0.0.1', '--no-proxy-server'])
    errors = []

    def page(name, w=390, h=844):
        c = b.new_context(viewport={'width': w, 'height': h}, locale='tr-TR', timezone_id='Europe/Istanbul', has_touch=True, is_mobile=w < 600)
        p = c.new_page()
        p.on('pageerror', lambda e: errors.append(name + ' ' + str(e)))
        p.on('console', lambda m: errors.append(name + ' console ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        p.goto(SITE)
        p.wait_for_function('typeof mediaReady!=="undefined"&&mediaReady')
        return p

    def sign(p, email, register):
        if register != p.evaluate('registering'):
            p.click('#authToggle')
        p.fill('#authEmail', email); p.fill('#authPassword', 'deneme-parola-1'); p.click('#authSubmit')

    def inside(p):
        p.wait_for_function('ready&&cloudStatus?.member&&document.getElementById("gate").hidden', timeout=15000)
        p.evaluate('for(const d of document.querySelectorAll("dialog[open]"))d.close()')

    A = page('A')
    sign(A, 'yaso@test.local', True); A.wait_for_selector('#createSpace:visible'); A.click('#createSpace'); inside(A)
    code = A.evaluate('cloudStatus.invite')
    B = page('B')
    sign(B, 'ceren@test.local', True); B.wait_for_selector('#joinCode:visible'); B.fill('#joinCode', code); B.click('#joinSubmit'); inside(B)
    A.reload(); A.wait_for_function('typeof mediaReady!=="undefined"&&mediaReady'); inside(A)
    check('both in one journal', A.evaluate('cloudStatus.together') and B.evaluate('cloudStatus.together'))

    # ---------------- moods
    n = A.evaluate('document.querySelectorAll("#moods [data-mood]").length')
    names = A.evaluate('[...document.querySelectorAll("#moods [data-mood]")].map(b=>b.textContent).join(",")')
    check('ten moods', n == 10, names)
    r = B.evaluate('(async()=>{try{await save("mood","hasta");return "ok"}catch(e){return e.message}})()')
    check('the server takes “hasta”', r == 'ok' and q("select mood from ia_entries where person='partner'") == 'hasta', r)

    # ---------------- love notes and the conversation
    A.wait_for_function('!document.getElementById("loveCard").hidden', timeout=8000)
    chips = A.evaluate('document.querySelectorAll("#loveChips .love-chip").length')
    check('twenty ready messages', chips == 20, chips)
    A.click('#loveChips .love-chip >> nth=2')
    A.wait_for_function('document.querySelectorAll("#chatList .bubble.mine").length===1', timeout=8000)
    check('a tap goes into the conversation', q('select count(*) from ia_messages') == 1)
    B.evaluate('loadChat()'); B.wait_for_function('document.querySelectorAll("#chatList .bubble.theirs").length===1', timeout=8000)
    check('the other one sees it in the conversation', True)
    B.fill('#loveText', 'Ben de seni ♡ akşam görüşürüz'); B.wait_for_timeout(300)
    left = B.evaluate('loveLeft()')
    B.click('#loveSend')
    B.wait_for_function('document.querySelectorAll("#chatList .bubble.mine").length===1', timeout=8000)
    A.evaluate('loadChat()'); A.wait_for_function('document.querySelectorAll("#chatList .bubble").length===2', timeout=8000)
    seen = A.evaluate('document.querySelector("#chatList .bubble.mine .bubble-time").textContent')
    check('own words go too, and the sender sees “görüldü”', 'görüldü' in seen, seen)
    check('the bell still gets love notes', q("select count(*) from ia_inbox where kind='love'") == 2)
    A.wait_for_timeout(10500)
    A.click('#loveChips .love-chip >> nth=0'); A.wait_for_timeout(1200)
    check('a second note after ten seconds is allowed', q('select count(*) from ia_messages') == 3, q('select count(*) from ia_messages'))
    A.evaluate('document.getElementById("loveCard").scrollIntoView()'); A.wait_for_timeout(400)
    A.locator('#loveCard').screenshot(path=OUT + '/love.png')

    # ---------------- finish both days so the partner's mood opens; the care button
    for who in ('yaso@test.local', 'ceren@test.local'):
        post('/__sql', f"""do $$ declare sp uuid; per text; d date := public.ia_today(); r bigint; k text; key text;
begin select m.space_id, m.person into sp, per from public.ia_members m join auth.users u on u.id = m.user_id where u.email = '{who}';
insert into public.ia_entries(space_id, day, person, mood, answer, note, choice) values (sp, d, per, 'mutlu', 'Bugün de seninle.', 'Akşam görüşürüz', '0000')
on conflict (space_id, day, person) do update set mood = case when public.ia_entries.mood = '' then excluded.mood else public.ia_entries.mood end,
 answer = excluded.answer, note = excluded.note, choice = excluded.choice;
foreach k in array array['photo','sketch'] loop key := to_char(d, 'YYYY-MM-DD') || '/' || per || '/' || k;
 update public.ia_spaces set rev = rev + 1 where id = sp returning rev into r;
 insert into public.ia_records(space_id, id, kind, person, data, blob, path, blob_rev, rev, deleted, updated_at)
 values (sp, key, k, per, jsonb_build_object('id', key, 'kind', k, 'day', to_char(d, 'YYYY-MM-DD'), 'person', per, 'caption', '',
   'strokes', jsonb_build_array(jsonb_build_array(jsonb_build_array(-9999, 12), jsonb_build_array(40, 40), jsonb_build_array(300, 200)), jsonb_build_array(jsonb_build_array(-9998, 51), jsonb_build_array(360, 180)))),
   case when k = 'photo' then 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==' end, null, case when k = 'photo' then r end, r, false, now())
 on conflict (space_id, id) do nothing; end loop; end $$;""")
    A.reload(); A.wait_for_function('typeof mediaReady!=="undefined"&&mediaReady'); inside(A); A.wait_for_timeout(1500)
    care = A.evaluate('({hidden:document.getElementById("moodCare").hidden,text:document.getElementById("moodCare").textContent,mood:document.getElementById("partnerMood").textContent})')
    check('partner is “hasta”: a get-well button appears', not care['hidden'] and 'Geçmiş olsun' in care['text'], care)

    # ---------------- pens
    pens = A.evaluate('({inks:document.querySelectorAll("#penTools .pen-ink").length,relay:document.querySelectorAll("#relayPenTools .pen-ink").length,stickers:document.querySelectorAll("#penTools .pen-sticker").length})')
    check('ten colours, a sticker tray, on both sketch papers', pens['inks'] == 10 and pens['relay'] == 10 and pens['stickers'] >= 20, pens)
    lines = A.evaluate("""(()=>{pen.mode='draw';pen.ink=1;pen.size=2;const a=startLine([10,10]).line;pen.mode='sticker';pen.sticker=3;pen.size=1;const s=startLine([50,50]).line;pen.mode='shape';pen.shape='heart';pen.ink=6;pen.size=1;const h=startLine([200,200]).line;pen.mode='erase';pen.size=1;const e=startLine([5,5]).line;pen.mode='draw';pen.ink=0;pen.size=0;const plain=startLine([1,1]).line;return {a:a[0],s:s[0],h:[h[0],h.length],e:e[0],plain,valid:[a,s,h,e,plain].every(l=>validStrokeList([l]))}})()""")
    check('pen styles are written as marks that old records still accept', lines['a'] == [-9999, 12] and lines['s'] == [-9998, 31] and lines['h'][0] == [-9999, 61] and lines['h'][1] > 20 and lines['e'] == [-9999, 101] and lines['plain'] == [[1, 1]] and lines['valid'], lines)
    A.evaluate("""(()=>{const card=document.querySelector('[data-task=sketch]');card.hidden=false;card.id='testSketch';strokes.splice(0,strokes.length,
      [[-9999,12],[60,60],[200,120],[340,80]],[[-9999,62],[60,260],[660,260]],[[-9998,51],[520,110]],[[-9998,111],[620,300]],startLine([420,200]).line,[[30,330],[120,300]]);
      pen.mode='shape';pen.shape='star';pen.ink=4;pen.size=1;strokes.push(startLine([150,200]).line);pen.mode='sticker';pen.sticker=0;pen.size=2;strokes.push(startLine([300,250]).line);pen.mode='draw';pen.ink=1;pen.size=1;savePen();renderPens();redraw();card.scrollIntoView()})()""")
    A.wait_for_timeout(500)
    A.locator('#testSketch').screenshot(path=OUT + '/sketch.png')
    A.evaluate("pen.mode='sticker';renderPens()"); A.wait_for_timeout(200)
    A.locator('#testSketch').screenshot(path=OUT + '/sketch-stickers.png')

    # ---------------- plans
    A.evaluate("""(async()=>{const day=today;const q=quizFor(day);await changeExtras([{id:'plan/'+day+'/0',kind:'plan',day,title:q[0][1],photoId:''}])})()""")
    A.wait_for_timeout(600)
    A.evaluate("tab(tabs.indexOf(document.getElementById('togetherTab')))"); A.wait_for_timeout(600)
    card = A.evaluate('document.querySelector("#planList .plan-card")?.innerText||""')
    ask = A.evaluate('quizFor(today)[0][0]')
    check('an old-style plan shows its quiz question', ask in card, card)
    A.fill('#planAddText', 'Cumartesi sahilde kahvaltı'); A.click('#planAddBtn'); A.wait_for_timeout(800)
    n_plans = A.evaluate('document.querySelectorAll("#planList .plan-card").length')
    check('a plan of our own can be added', n_plans == 2, n_plans)
    A.click('#planList .plan-card >> nth=0 >> text=✓ Yaptık!'); A.wait_for_timeout(800)
    score = A.evaluate('document.getElementById("planScore").textContent')
    check('“Yaptık!” counts', '1 tanesi yapıldı' in score, score)
    bk = A.evaluate("""(()=>{const rec=[...media.values()].find(x=>x.kind==='plan'&&x.id.includes('/m'));try{return JSON.stringify(restoreRecord(JSON.parse(JSON.stringify(rec))))}catch(e){return 'ERR '+e.message}})()""")
    check('a backup keeps our own plan', bk.startswith('{') and 'Cumartesi' in bk, bk)
    A.evaluate('document.getElementById("plansSection").scrollIntoView()'); A.wait_for_timeout(300)
    A.locator('#plansSection').screenshot(path=OUT + '/plans.png')

    # ---------------- content
    c = A.evaluate('({s:sketchIdeas.length,p:photoIdeas.length,rev:bank.rev,q:bank.kinds.question.length,a:bank.kinds.quizA.length,b:bank.kinds.quizB.length,k:bank.kinds.quizK.length,quote:bank.kinds.quote.length})')
    check('a year of prompts and content', c['s'] >= 366 and c['p'] >= 366 and c['rev'] == 2 and min(c['q'], c['a'], c['b'], c['k'], c['quote']) >= 366, c)
    seq = A.evaluate("(()=>{const out=new Set();let d=today;for(let i=0;i<366;i++){out.add(byDay(sketchIdeas,d)+'|'+byDay(photoIdeas,d));d=new Date(Date.parse(d)+86400000).toISOString().slice(0,10)}return out.size})()")
    check('no sketch or photo prompt repeats for 366 days', seq == 366, seq)

    # ---------------- full pages, to look at
    for p, name in ((A, 'A'), (B, 'B')):
        for t in ('todayTab', 'responsesTab', 'skyTab', 'togetherTab', 'profileTab'):
            if p.evaluate(f"!!document.getElementById('{t}')"):
                p.evaluate(f"tab(tabs.indexOf(document.getElementById('{t}')));scrollTo(0,0)"); p.wait_for_timeout(700)
                p.screenshot(path=f'{OUT}/{name}-{t}.png', full_page=True)
    check('no script errors', not errors, ' | '.join(errors))
    b.close()
print(f'{fails} FAILURES' if fails else 'ALL PASSED')
