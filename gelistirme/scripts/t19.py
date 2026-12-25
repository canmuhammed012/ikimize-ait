"""Güncelleme 19 testleri: yerel test sunucusunda (shim + Postgres) iki kişilik bir günlükle."""
import json, sys, time, urllib.request, io
from playwright.sync_api import sync_playwright

SITE = 'http://gunluk.example:8765/' + (sys.argv[1] if len(sys.argv) > 1 else 'cloud.html')
OUT = '/home/claude/ia/test/shots'
fails = 0


def check(name, ok, extra=''):
    global fails
    if not ok:
        fails += 1
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok or not extra else ' — ' + str(extra)[:500]), flush=True)


def post(path, body):
    req = urllib.request.Request('http://127.0.0.1:8787' + path, data=body.encode(), method='POST')
    return json.loads(urllib.request.urlopen(req).read() or b'null')


def q(sql):
    return post('/__q', sql)['value']


FINISH = """do $$ declare sp uuid; per text; d date := public.ia_today(); r bigint; k text; key text;
begin select m.space_id, m.person into sp, per from public.ia_members m join auth.users u on u.id = m.user_id where u.email = '{who}';
insert into public.ia_entries(space_id, day, person, mood, answer, note, choice) values (sp, d, per, '{mood}', 'Bugün de seninle.', 'Akşam görüşürüz', '0000')
on conflict (space_id, day, person) do update set mood = excluded.mood, answer = excluded.answer, note = excluded.note, choice = excluded.choice;
foreach k in array array['photo','sketch'] loop key := to_char(d, 'YYYY-MM-DD') || '/' || per || '/' || k;
 update public.ia_spaces set rev = rev + 1 where id = sp returning rev into r;
 insert into public.ia_records(space_id, id, kind, person, data, blob, path, blob_rev, rev, deleted, updated_at)
 values (sp, key, k, per, jsonb_build_object('id', key, 'kind', k, 'day', to_char(d, 'YYYY-MM-DD'), 'person', per, 'caption', '',
   'strokes', jsonb_build_array(jsonb_build_array(jsonb_build_array(40, 40), jsonb_build_array(300, 200)))),
   case when k = 'photo' then 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==' end, null, case when k = 'photo' then r end, r, false, now())
 on conflict (space_id, id) do nothing; end loop; end $$;"""

post('/__sql', "truncate public.ia_spaces cascade; truncate auth.users cascade; truncate public.ia_push, public.ia_notified, public.ia_days, public.ia_inbox, public.ia_messages")

import os
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--host-resolver-rules=MAP gunluk.example 127.0.0.1', '--no-proxy-server', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--unsafely-treat-insecure-origin-as-secure=http://gunluk.example:8765'])
    errors = []

    def page(name, w=390, h=844):
        c = b.new_context(viewport={'width': w, 'height': h}, locale='tr-TR', timezone_id='Europe/Istanbul', has_touch=True, is_mobile=w < 600, permissions=['microphone'])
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
        p.wait_for_function('typeof ready!=="undefined"&&ready&&cloudStatus?.member&&document.getElementById("gate").hidden', timeout=15000)
        p.evaluate('for(const d of document.querySelectorAll("dialog[open]"))d.close()')

    def reload(p):
        p.reload(); p.wait_for_function('typeof mediaReady!=="undefined"&&mediaReady'); inside(p); p.wait_for_timeout(800)

    A = page('A')
    sign(A, 'yaso@test.local', True); A.wait_for_selector('#createSpace:visible'); A.click('#createSpace'); inside(A)
    code = A.evaluate('cloudStatus.invite')
    B = page('B')
    sign(B, 'ceren@test.local', True); B.wait_for_selector('#joinCode:visible'); B.fill('#joinCode', code); B.click('#joinSubmit'); inside(B)
    reload(A)
    check('both in one journal', A.evaluate('cloudStatus.together') and B.evaluate('cloudStatus.together'))

    # ---------------- the conversation: live, typing, reactions, delete
    A.click('#navChat'); A.wait_for_function('document.getElementById("chatSheet").open')
    A.fill('#loveText', 'Akşam ne yapıyoruz?'); A.click('#loveSend')
    A.wait_for_function('document.querySelectorAll("#chatList .bubble.mine").length===1', timeout=8000)
    t0 = time.time()
    B.click('#navChat'); B.wait_for_function('document.querySelectorAll("#chatList .bubble.theirs").length===1', timeout=8000)
    check('a tap on a message hint is shown', B.is_visible('#chatHint'))
    B.fill('#loveText', 'Film')
    A.wait_for_function('!document.getElementById("chatTyping").hidden', timeout=9000)
    check('the other one sees “yazıyor…”', True)
    B.click('#loveSend')
    t1 = time.time()
    A.wait_for_function('document.querySelectorAll("#chatList .bubble.theirs").length===1', timeout=9000)
    check('a message shows up in the open conversation within seconds', time.time() - t1 < 8, round(time.time() - t1, 1))
    A.wait_for_function('document.getElementById("chatTyping").hidden', timeout=9000)
    check('“yazıyor…” goes away once the message is there', True)
    B.click('#chatList .bubble.theirs'); B.wait_for_selector('#chatList .chat-menu')
    check('a tap opens six emoji, no delete on her message', B.evaluate('document.querySelectorAll("#chatList .chat-menu .chat-emoji").length') == 6 and not B.evaluate('!!document.querySelector("#chatList .chat-menu .chat-delete")'))
    B.click('#chatList .chat-menu .chat-emoji >> nth=0'); B.wait_for_timeout(1200)
    check('the emoji is saved on the message', q("select reacts->>'partner' from ia_messages where body='Akşam ne yapıyoruz?'") == '❤️')
    A.wait_for_function('document.querySelector("#chatList .bubble.mine .bubble-react")?.textContent==="❤️"', timeout=9000)
    check('the sender sees the ❤️ under the message', True)
    A.wait_for_timeout(800)
    check('the sender is told in the bell', q("select count(*) from ia_inbox where kind='react' and body like '%mesajına ❤️%'") == 1, q("select string_agg(body,'|') from ia_inbox"))
    B.click('#chatList .bubble.theirs'); B.wait_for_selector('#chatList .chat-menu'); B.click('#chatList .chat-menu .chat-emoji.on'); B.wait_for_timeout(1200)
    check('the same emoji again takes it back', q("select reacts::text from ia_messages where body='Akşam ne yapıyoruz?'") == '{}')
    B.click('#chatList .bubble.mine'); B.wait_for_selector('#chatList .chat-menu .chat-delete')
    B.click('#chatList .chat-menu .chat-delete'); check('delete asks once more', 'Evet' in B.evaluate('document.querySelector("#chatList .chat-delete").textContent'))
    B.click('#chatList .chat-menu .chat-delete'); B.wait_for_timeout(1200)
    check('own message is deleted', q("select count(*) from ia_messages where body='Film'") == 0 and B.evaluate('document.querySelectorAll("#chatList .bubble.mine").length') == 0)
    A.wait_for_function('document.querySelectorAll("#chatList .bubble.theirs").length===0', timeout=9000)
    check('…and goes from the other one\'s screen too', True)
    mine_id = q("select id from ia_messages where body='Akşam ne yapıyoruz?'")
    r = B.evaluate('(async()=>{try{await rpc("ia_message_delete",{p_id:%d});return "deleted"}catch(e){return e.message}})()' % mine_id)
    check('nobody can delete the other one\'s message', r != 'deleted' and q("select count(*) from ia_messages where id=%d" % mine_id) == 1, r)
    A.screenshot(path=OUT + '/chat19.png')
    A.click('#chatClose'); B.click('#chatClose')

    # ---------------- good morning / good night
    for P in (A, B):
        P.evaluate('ritualClock=()=>{const d=new Date();d.setHours(21,30,0,0);return d};loadRitual(true)')
    A.wait_for_function('!document.getElementById("ritualCard").hidden', timeout=8000)
    check('at night: an “İyi geceler” card', A.evaluate('document.getElementById("ritualTitle").textContent') == 'İyi geceler' and 'İyi geceler de' in A.evaluate('document.getElementById("ritualGo").textContent'))
    A.click('#ritualGo'); A.wait_for_timeout(1500)
    check('a tap is saved', q("select count(*) from ia_rituals where kind='night' and person='self'") == 1)
    check('the other one is told', q("select count(*) from ia_inbox where body like '%iyi geceler dedi%'") == 1)
    B.evaluate('loadRitual(true)'); B.wait_for_timeout(1200)
    check('she sees that he said it', 'Sevgilin sana iyi geceler dedi' in B.evaluate('document.getElementById("ritualText").textContent'))
    q_prev = "insert into ia_rituals(space_id, day, person, kind) select space_id, (now() at time zone 'Europe/Istanbul')::date - 1, person, 'night' from ia_members"
    post('/__sql', q_prev)
    B.click('#ritualGo'); B.wait_for_timeout(1500)
    txt = B.evaluate('[document.getElementById("ritualText").textContent,document.getElementById("ritualStreak").textContent]')
    check('both: a good-night streak of two nights', 'İkiniz de' in txt[0] and '2 gecedir' in txt[1], txt)
    A.evaluate('ritualClock=()=>{const d=new Date();d.setHours(8,0,0,0);return d};loadRitual(true)'); A.wait_for_timeout(1200)
    check('in the morning: “Günaydın de”', A.evaluate('document.getElementById("ritualTitle").textContent') == 'Günaydın' and A.is_visible('#ritualGo'))
    A.evaluate('ritualClock=()=>{const d=new Date();d.setHours(2,0,0,0);return d}'); day2 = A.evaluate('ritualNow()')
    check('after midnight a good night still belongs to the evening before', day2['kind'] == 'night' and day2['day'] < A.evaluate('ymdLocal(new Date())'), day2)
    A.evaluate('ritualClock=()=>{const d=new Date();d.setHours(15,0,0,0);return d};renderRitual()')
    check('in the afternoon the card steps aside', A.evaluate('document.getElementById("ritualCard").hidden'))
    A.evaluate('ritualClock=()=>{const d=new Date();d.setHours(21,30,0,0);return d};loadRitual(true)')

    # ---------------- a kindness for the partner's mood
    A.evaluate('renderCare({mood:"yorgun"})')
    care = A.evaluate('({hidden:document.getElementById("careCard").hidden,mood:document.getElementById("careMood").textContent,idea:document.getElementById("careIdea").textContent,send:document.getElementById("careSend").textContent})')
    check('partner is tired: an idea and a ready message', not care['hidden'] and care['mood'] == 'Sevgilin bugün yorgun' and len(care['idea']) > 20 and 'kahve' in care['send'], care)
    A.click('#careMore'); idea2 = A.evaluate('document.getElementById("careIdea").textContent')
    check('“Başka öneri” gives another one', idea2 != care['idea'] and len(idea2) > 20)
    A.evaluate('renderCare({mood:""})')
    check('no mood, no card', A.evaluate('document.getElementById("careCard").hidden'))
    n = A.evaluate('Object.values(careIdeas).every(list=>list.length>=6)&&Object.keys(careIdeas).length===10&&moods.every(([code])=>careIdeas[code])')
    check('all ten moods have ideas', n)

    # ---------------- the dream jar
    A.click('#togetherTab'); A.evaluate("document.querySelectorAll('.seg-off').forEach(e=>e.classList.remove('seg-off'))"); A.wait_for_function('!document.getElementById("jarCard").hidden&&!!document.getElementById("jarTitle")', timeout=8000)
    check('Birlikte opens with the jar ready to be set', A.is_visible('#jarTitle'))
    A.click('#jarBody .jar-ideas .love-chip >> nth=0')
    check('an idea fills the name', 'balon' in A.evaluate('document.getElementById("jarTitle").value'))
    A.fill('#jarTarget', '1.000'); A.click('#jarBody .jar-form .action'); A.wait_for_timeout(1500)
    check('the dream is saved', q("select title||'|'||target::text||'|'||unit from ia_jars") == 'Kapadokya’da balon turu|1000.00|₺', q("select title||'|'||target from ia_jars"))
    check('the other one hears about it', q("select count(*) from ia_inbox where body like '%yeni bir hayal%'") == 1)
    A.fill('#jarAmount', '50'); A.click('#jarBody .jar-add .action'); A.wait_for_timeout(1300)
    A.click('#jarBody .jar-list .link-button'); A.click('#jarBody .jar-list .link-button'); A.wait_for_timeout(1300)
    check('your own addition can be taken back', q('select count(*) from ia_jar_adds') == 0, q('select count(*) from ia_jar_adds'))
    B.click('#togetherTab'); B.evaluate("document.querySelectorAll('.seg-off').forEach(e=>e.classList.remove('seg-off'))"); B.evaluate('loadJar(true)'); B.wait_for_selector('#jarAmount')
    B.fill('#jarAmount', '250,50'); B.fill('#jarNote', 'Kahveden artanlar'); B.click('#jarBody .jar-add .action'); B.wait_for_timeout(1300)
    check('she drops 250,50 ₺ in', q('select sum(amount)::float8 from ia_jar_adds') == 250.5, q('select sum(amount)::float8 from ia_jar_adds'))
    A.evaluate('loadJar(true)'); A.wait_for_timeout(1000)
    jt = A.evaluate('document.getElementById("jarBody").textContent')
    check('he sees it: total and who put in what', '250,5 ₺ / 1.000 ₺' in jt and 'Sevgilin 250,5 ₺' in jt and 'Kahveden artanlar' in jt, jt[:300])
    A.screenshot(path=OUT + '/jar.png', full_page=False)
    A.fill('#jarAmount', '800'); A.click('#jarBody .jar-add .action'); A.wait_for_timeout(1500)
    check('full: the dream comes true', q('select count(*) from ia_jars where done_at is not null') == 1 and A.evaluate('document.getElementById("jarCard").classList.contains("full")'))
    check('…and she is told', q("select count(*) from ia_inbox where body like '%kumbaranız doldu%'") == 1)
    A.click('#jarBody > button.action'); A.wait_for_selector('#jarTitle')
    A.fill('#jarTitle', 'Yeni kask'); A.fill('#jarTarget', '300'); A.select_option('#jarUnit', '€'); A.click('#jarBody .jar-form .action'); A.wait_for_timeout(1500)
    jt = A.evaluate('document.getElementById("jarBody").textContent')
    check('a new dream; the old one is on the shelf', 'Yeni kask' in jt and '€0 / €300' in jt and 'Gerçekleşen hayaller' in jt and 'balon' in jt, jt[:300])
    A.screenshot(path=OUT + '/jar-full.png', full_page=True)
    r = B.evaluate('(async()=>{try{await rpc("ia_jar_add",{p_amount:-5,p_note:""});return "ok"}catch(e){return e.message}})()')
    check('a negative amount is refused', r != 'ok', r)

    # ---------------- the finished day folds up
    for who, mood in (('yaso@test.local', 'mutlu'), ('ceren@test.local', 'yorgun')):
        post('/__sql', FINISH.replace('{who}', who).replace('{mood}', mood))
    reload(A); A.click('#todayTab'); A.wait_for_timeout(800)
    st = A.evaluate('({fold:document.getElementById("dailyFlow").classList.contains("day-complete"),sum:document.getElementById("finishSummary").textContent,track:getComputedStyle(document.getElementById("taskTrack")).display})')
    check('a finished day folds into one line', st['fold'] and st['track'] == 'none' and 'Sevgilin de tamamladı' in st['sum'], st)
    A.click('#flowExpand'); check('“Adımları göster” opens it', A.evaluate('!document.getElementById("dailyFlow").classList.contains("day-complete")'))
    A.click('#flowExpand')
    care = A.evaluate('({hidden:document.getElementById("careCard").hidden,mood:document.getElementById("careMood").textContent})')
    check('her real mood (yorgun) brings the kindness card', not care['hidden'] and 'yorgun' in care['mood'], care)
    A.screenshot(path=OUT + '/today19.png', full_page=True)

    # ---------------- the year as a story
    check('Bugün shows the year banner in late December', A.is_visible('#yearBanner') and "2026'mız" in A.evaluate('document.getElementById("yearBannerTitle").textContent'))
    check('Turkish endings for other years', A.evaluate('[2026,2027,2028,2029,2030,2023,2024,2025,2021,2040].map(yearName).join(",")') == "2026'mız,2027'miz,2028'imiz,2029'umuz,2030'umuz,2023'ümüz,2024'ümüz,2025'imiz,2021'imiz,2040'ımız")
    A.click('#yearBanner'); A.wait_for_function('document.getElementById("yearDialog").open', timeout=8000)
    n = A.evaluate('yearSlides.length'); kinds = A.evaluate('yearSlides.map(s=>s.kicker).join(" | ")')
    check('a story of several slides from our data', n >= 6 and 'Mesajlarımız' in kinds and 'Günaydın ve iyi geceler' in kinds and 'Ruh hâllerimiz' in kinds, kinds)
    A.screenshot(path=OUT + '/year-1.png')
    for i in range(n - 1):
        A.click('#yearNext'); A.wait_for_timeout(250)
        if i == 1: A.screenshot(path=OUT + '/year-moods.png')
    check('the last slide offers the year card', A.is_visible('#yearSave'))
    A.screenshot(path=OUT + '/year-end.png')
    A.click('#yearSave'); A.wait_for_function('document.getElementById("saveDialog").open', timeout=8000)
    check('the year card opens in the save preview', A.evaluate('document.getElementById("savePreview").naturalWidth') == 1080 or A.evaluate('!!document.getElementById("savePreview").src'))
    A.wait_for_timeout(600); A.screenshot(path=OUT + '/year-card.png')
    A.evaluate('document.getElementById("saveDialog").close()')
    check('after watching, the banner steps aside; Birlikte keeps it', A.evaluate('document.getElementById("yearBanner").hidden') and not A.evaluate('document.getElementById("yearCard").hidden'))

    # ---------------- backup: messages, jars and rituals go along and come back
    A.click('#navChat'); A.wait_for_function('document.getElementById("chatSheet").open')
    buf = io.BytesIO()
    from PIL import Image
    Image.new('RGB', (500, 400), (120, 180, 240)).save(buf, 'JPEG'); open('/tmp/p19.jpg', 'wb').write(buf.getvalue())
    A.wait_for_timeout(4500)
    A.set_input_files('#chatPhoto', '/tmp/p19.jpg'); A.wait_for_selector('#chatPending:not([hidden])'); A.click('#chatPending .action'); A.wait_for_timeout(1500)
    A.click('#chatClose')
    before = q('select count(*) from ia_messages')
    data = A.evaluate('(async()=>{const blob=await exportBackup();const t=await blob.text();window.__bk=t;const j=JSON.parse(t);return {m:j.server.messages.length,photo:j.server.messages.filter(x=>x.kind==="photo"&&x.media.startsWith("data:image/")).length,j:j.server.jars.length,adds:j.server.jars.reduce((n,x)=>n+x.adds.length,0),r:j.server.rituals.length,v:j.version}})()')
    check('the backup file holds the messages, photo included, the jars and the rituals', data['m'] == before and data['photo'] == 1 and data['j'] == 2 and data['adds'] == 2 and data['r'] == 4 and data['v'] == 1, data)
    post('/__sql', 'delete from ia_messages; delete from ia_jars; delete from ia_rituals')
    A.evaluate('(async()=>{await importBackup(new File([window.__bk],"yedek.json",{type:"application/json"}))})()'); A.wait_for_timeout(3500)
    got = [q('select count(*) from ia_messages'), q("select count(*) from ia_messages where kind='photo' and media like 'data:image/%'"), q('select count(*) from ia_jars'), q('select count(*) from ia_jar_adds'), q('select count(*) from ia_rituals'), q('select count(*) from ia_jars where closed_at is null')]
    check('…and a restore puts them back', got == [before, 1, 2, 2, data['r'], 1], got)
    A.evaluate('(async()=>{await importBackup(new File([window.__bk],"yedek.json",{type:"application/json"}))})()'); A.wait_for_timeout(3000)
    got2 = [q('select count(*) from ia_messages'), q('select count(*) from ia_jars'), q('select count(*) from ia_rituals')]
    check('restoring twice adds nothing twice', got2 == [before, 2, data['r']], got2)

    # ---------------- content and the tidy-up
    bank = json.load(open('/home/claude/ia/test/www/icerik.json', encoding='utf-8'))
    item = [i for i in bank['items'] if i[0] == 2108][0]
    check('content bank rev 3: short quiz prompts are whole questions', bank['rev'] == 3 and item[2][0] == 'Birlikte geçiremediğimiz bir günü nasıl telafi edelim?' and A.evaluate('bankSeed.rev') == 3, item)
    post('/__sql', "insert into ia_notified(space_id, person, kind, day) select space_id, person, 'eski', (now() at time zone 'Europe/Istanbul')::date - 40 from ia_members; select public.ia_tidy()")
    check('the nightly tidy-up clears old notification marks', q("select count(*) from ia_notified where kind='eski'") == 0 and q('select count(*) from ia_notified') > 0)

    A.evaluate('document.documentElement.dataset.theme="dark"'); A.click('#togetherTab'); A.wait_for_timeout(500); A.screenshot(path=OUT + '/jar-dark.png')
    check('no script errors', not errors, errors[:6])
    b.close()
print('ALL PASSED' if not fails else f'{fails} FAILURES')
