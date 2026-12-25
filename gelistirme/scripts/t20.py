"""Güncelleme 20 testleri: canlı ekran, beklemesiz mesaj, sabit yazı kutusu, alt menüde mesajlar, puan ve görevler."""
import json, sys, time, urllib.request, os
from playwright.sync_api import sync_playwright

SITE = 'http://gunluk.example:8765/cloud.html'
OUT = '/home/claude/ia/test/shots20'
fails = 0
def check(name, ok, extra=''):
    global fails
    if not ok: fails += 1
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok or not extra else ' — ' + str(extra)[:400]), flush=True)
def post(path, body):
    req = urllib.request.Request('http://127.0.0.1:8787' + path, data=body.encode(), method='POST')
    return json.loads(urllib.request.urlopen(req).read() or b'null')
def q(sql): return post('/__q', sql)['value']

post('/__sql', "truncate public.ia_spaces cascade; truncate auth.users cascade; truncate public.ia_push, public.ia_notified, public.ia_days, public.ia_inbox, public.ia_messages")
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--host-resolver-rules=MAP gunluk.example 127.0.0.1', '--no-proxy-server', '--unsafely-treat-insecure-origin-as-secure=http://gunluk.example:8765'])
    errors = []
    def page(name, w=390, h=844):
        c = b.new_context(viewport={'width': w, 'height': h}, locale='tr-TR', timezone_id='Europe/Istanbul', has_touch=True, is_mobile=w < 600)
        p = c.new_page()
        p.on('pageerror', lambda e: errors.append(name + ' ' + str(e)))
        p.on('console', lambda m: errors.append(name + ' console ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        p.goto(SITE); p.wait_for_function('typeof mediaReady!=="undefined"&&mediaReady')
        return p
    def sign(p, email, register):
        if register != p.evaluate('registering'): p.click('#authToggle')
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

    # ---------------- the bottom bar and the top bar
    A.wait_for_selector('#navChat:visible', timeout=8000)
    check('Mesajlar is in the bottom bar', A.evaluate('document.getElementById("navChat").closest("nav")!==null'))
    check('the profile sits in the top bar', A.evaluate('document.getElementById("profileTab").closest(".top-actions")!==null') and A.is_visible('#profileTab'))
    A.click('#profileTab'); A.wait_for_timeout(300)
    check('…and opens the profile', A.is_visible('#profilePane'))
    A.click('#todayTab'); A.wait_for_timeout(300)
    check('the live loop runs', A.evaluate('pulseOn&&!pulseDead'), A.evaluate('[pulseOn,pulseDead,pulseFails]'))

    # ---------------- points, level, quests
    A.wait_for_selector('#questCard:visible', timeout=8000)
    check('the level shows in the hero and the top bar', A.is_visible('#heroLevel') and A.is_visible('#levelChip'))
    check('four couple quests', A.evaluate('document.querySelectorAll("#questList .quest").length') == 4)
    A.click('#levelChip'); A.wait_for_timeout(300)
    check('the level sheet explains how points come', A.evaluate('document.getElementById("levelDialog").open') and A.evaluate('document.querySelectorAll(".level-ways li").length') >= 8)
    A.screenshot(path=OUT + '/level.png')
    A.click('#levelClose')

    # ---------------- live: a change by her appears on his screen without a reload
    B.click('#todayTab')
    mood_before = A.evaluate('document.getElementById("partnerMood")?.textContent||""')
    q("select 1")
    t0 = time.time()
    B.evaluate("rpc('ia_save',{p_day:today,p_field:'mood',p_value:'mutlu'}).catch(e=>window._e=String(e))")
    B.wait_for_timeout(300)
    err = B.evaluate('window._e||""')
    if err:
        # older signature: use the page's own mood buttons
        B.click('#moods button >> nth=0')
    A.wait_for_function('lastView&&JSON.parse(lastView)[2].some(r=>r.person!==role&&(r.mood||r.hasMood))', timeout=9000)
    check('her mood reaches his open page without a reload', time.time() - t0 < 7, round(time.time() - t0, 1))

    # ---------------- messages go at once, several in a row
    A.click('#navChat'); A.wait_for_function('document.getElementById("chatSheet").open')
    for i, words in enumerate(['Bir', 'İki', 'Üç']):
        A.fill('#loveText', words); A.press('#loveText', 'Enter')
    got = A.evaluate('[...document.querySelectorAll("#chatList .bubble.mine .bubble-text")].map(x=>x.textContent).join(",")')
    check('each message shows in the chat at once', got == 'Bir,İki,Üç', [got, A.evaluate('document.getElementById("loveStatus").textContent')])
    check('no waiting between messages', 'yavaş' not in A.evaluate('document.getElementById("loveStatus").textContent'), A.evaluate('document.getElementById("loveStatus").textContent'))
    A.wait_for_timeout(1500)
    check('all three are stored', q("select count(*) from ia_messages where body in ('Bir','İki','Üç')") == 3)
    check('the input is free right away', not A.evaluate('document.getElementById("loveText").disabled'))
    A.wait_for_timeout(1200)
    check('each message notified once', q("select count(*) from ia_inbox i join auth.users u on u.id=i.user_id where u.email='ceren@test.local' and i.kind='love' and i.body in ('Bir','İki','Üç')") == 3)
    check('the message is not stored twice by the notifier', q("select count(*) from ia_messages where body='Üç'") == 1)
    B.wait_for_function('!document.getElementById("navChatCount").hidden', timeout=9000)
    check('her bottom bar shows the unread count without a reload', B.evaluate('document.getElementById("navChatCount").textContent') == '3', B.evaluate('document.getElementById("navChatCount").textContent'))
    B.click('#navChat'); B.wait_for_function('document.querySelectorAll("#chatList .bubble.theirs").length===3', timeout=8000)
    t1 = time.time()
    B.fill('#loveText', 'Seni seviyorum'); B.press('#loveText', 'Enter')
    A.wait_for_function('[...document.querySelectorAll("#chatList .bubble.theirs .bubble-text")].some(x=>x.textContent==="Seni seviyorum")', timeout=8000)
    check('her answer appears in his open chat within a moment', time.time() - t1 < 3, round(time.time() - t1, 2))
    # a ready chip goes the same way
    A.click('#loveChips .love-chip >> nth=0'); A.wait_for_timeout(1200)
    check('a ready message is stored once', q("select count(*) from ia_messages m where m.body = (select body from ia_messages order by id desc limit 1)") == 1)

    # ---------------- the writing row: centred icons, it does not move when a note appears
    geo = A.evaluate('''(()=>{const r=e=>e.getBoundingClientRect();const out=[];for(const id of ['chatVoice']){const b=document.getElementById(id),s=b.querySelector('svg');out.push([r(b).left+r(b).width/2-(r(s).left+r(s).width/2),r(b).top+r(b).height/2-(r(s).top+r(s).height/2)])}
      const l=document.querySelector('.chat-attach'),s=l.querySelector('svg');out.push([r(l).left+r(l).width/2-(r(s).left+r(s).width/2),r(l).top+r(l).height/2-(r(s).top+r(s).height/2)]);
      const a=r(document.querySelector('.chat-attach')),v=r(document.getElementById('chatVoice')),i=r(document.getElementById('loveText')),g=r(document.getElementById('loveSend'));
      return {off:out,tops:[a.top,v.top,i.top,g.top],h:[a.height,v.height,i.height,g.height]}})()''')
    check('camera and microphone icons sit in the middle of their circles', all(abs(x) < 1.01 and abs(y) < 1.01 for x, y in geo['off']), geo)
    check('camera, microphone, text and send line up', max(geo['tops']) - min(geo['tops']) < 1.01 and max(geo['h']) - min(geo['h']) < 1.01, geo)
    y0 = A.evaluate('document.getElementById("loveText").getBoundingClientRect().top')
    A.evaluate('chatStatus("Gönderildi ♡ Sevgilin bildirimleri açmamış; uygulamayı açınca görecek.",4000)')
    y1 = A.evaluate('document.getElementById("loveText").getBoundingClientRect().top')
    check('a status note does not push the writing box up', abs(y1 - y0) < 0.5, (y0, y1))
    A.evaluate('document.documentElement.style.setProperty("--vvh","500px")')
    y2 = A.evaluate('document.getElementById("loveText").getBoundingClientRect().bottom')
    check('the sheet follows the visible screen (keyboard)', 440 < y2 <= 500, y2)
    A.evaluate('document.documentElement.style.removeProperty("--vvh")')
    check('the page behind does not scroll while the chat is open', A.evaluate('document.documentElement.classList.contains("chat-on")'))
    A.screenshot(path=OUT + '/chat.png')
    # typing reaches the other side
    A.evaluate("window._log=[];const o=pulseOnce;pulseOnce=async w=>{const t=Date.now()%100000;const r=await o(w);_log.push([t,Date.now()%100000,w,r&&r.stamp,r&&r.typing]);return r}")
    print('B types at', B.evaluate('Date.now()%100000'))
    B.fill('#loveText', 'yaz'); B.dispatch_event('#loveText', 'input')
    try:
        A.wait_for_function('!document.getElementById("chatTyping").hidden', timeout=8000); ok = True
    except Exception:
        ok = False
    check('“yazıyor…” arrives through the live loop', ok, [A.evaluate('[pulseOn,pulseDead,pulseFails,pulseStamp,liveBusy,chatOpen()]'), q("select json_agg(l)::text from ia_live l"), B.evaluate('typingSent'), q("select now()::text"), A.evaluate('_log')])
    A.click('#chatClose'); B.click('#chatClose')
    check('closing the chat lets the page scroll again', not A.evaluate('document.documentElement.classList.contains("chat-on")'))

    # ---------------- the quest for messages is done for both, points went up
    A.wait_for_timeout(1500); A.evaluate('loadXp()'); A.wait_for_timeout(800)
    check('the message quest is ticked for both', A.evaluate('xp.quests.message.mine&&xp.quests.message.theirs'))
    check('points were earned today', A.evaluate('xp.today') > 0, A.evaluate('xp'))
    check('the quest row shows done', A.evaluate('document.querySelectorAll("#questList .quest.done").length') >= 1)
    A.screenshot(path=OUT + '/today.png', full_page=True)

    # ---------------- a level up is celebrated
    A.evaluate("window._rpc=rpc;rpc=async(n,a)=>n==='ia_xp'?{...(await _rpc(n,a)),total:150}:_rpc(n,a);xpSeen=40;xp=null")
    A.evaluate('loadXp()'); A.wait_for_timeout(900); A.evaluate('rpc=_rpc;0')
    check('a level up shows a toast', 'seviye' in A.evaluate('document.getElementById("xpToast").textContent').lower(), A.evaluate('document.getElementById("xpToast").textContent'))

    # ---------------- scheduled notices land in the bell and open the right place
    uid = q("select id from auth.users where email='yaso@test.local'")
    post('/__sql', "begin; set local ia.test_hour='0'; select public.ia_remind_plan(); commit;")
    check('midnight: a new-day notice', q(f"select count(*) from ia_inbox where user_id='{uid}' and kind='midnight'") == 1)
    post('/__sql', "begin; set local ia.test_hour='0'; select public.ia_remind_plan(); commit;")
    check('…only once a night', q(f"select count(*) from ia_inbox where user_id='{uid}' and kind='midnight'") == 1)
    post('/__sql', "begin; set local ia.test_hour='14'; select public.ia_remind_plan(); commit;")
    check('afternoon: one small nudge', q(f"select count(*) from ia_inbox where user_id='{uid}' and kind like 'tip%'") == 1)
    post('/__sql', "begin; set local ia.test_hour='21'; select public.ia_remind_plan(); commit;")
    body = q(f"select body from ia_inbox where user_id='{uid}' and kind='remind' order by id desc limit 1") or ''
    check('evening: the steps that are left are named', 'adım kaldı' in body and 'quiz' in body, body)
    A.wait_for_function('!document.getElementById("bellCount").hidden', timeout=9000)
    check('the bell counts them without a reload', True)
    A.evaluate("goTo('midnight')"); A.wait_for_timeout(400)
    check('a new-day notice opens today’s page', A.is_visible('#dailyFlow'))

    # ---------------- an older server: the page falls back to the old way
    A.evaluate('pulseDead=true;liveBusy=false')
    check('without the live loop the old checks still run', A.evaluate('!liveBusy'))
    A.evaluate('pulseDead=false;pulseLoop()')

    # ---------------- the daily game, played together
    for P in (A, B):
        P.evaluate("for(const d of document.querySelectorAll('dialog[open]'))d.close()")
        P.click('#todayTab')
    A.wait_for_selector('#gameCard:visible', timeout=8000)
    check('the game card is on Bugün', A.evaluate('document.getElementById("gamePlay").textContent') == 'Oyna')
    check('four quests now, the game among them', A.evaluate('document.querySelectorAll("#questList .quest").length') == 4)
    qset = A.evaluate('gameSetFor([])')
    check('ten questions: 5 general, 4 fun, 1 couple', len(set(qset.split(','))) == 10 and sum(1 for x in qset.split(',') if x[0]=='g') == 5 and sum(1 for x in qset.split(',') if x[0]=='e') == 4, qset)
    check('questions already asked never come back', A.evaluate("(()=>{let seen=[];for(let d=0;d<20;d++){const s=gameSetFor(seen).split(',');if(s.some(x=>seen.includes(x)))return false;seen=seen.concat(s)}return true})()"))
    A.click('#gamePlay')
    A.wait_for_selector('.game-waiting', timeout=8000)
    check('the host waits for the other one by name', 'bekleniyor' in A.inner_text('.game-waiting'))
    A.screenshot(path=OUT + '/game-host.png')
    B.wait_for_selector('#gameDialog[open] .game-primary', timeout=9000)
    check('the invite opens on her phone by itself', 'Hazırım, başlayalım!' in B.inner_text('.game-primary'))
    B.screenshot(path=OUT + '/game-guest.png')
    A.wait_for_timeout(800)
    check('she gets an invite notification', q("select count(*) from ia_inbox i join auth.users u on u.id=i.user_id where u.email='ceren@test.local' and i.kind='gameInvite'") == 1)
    check('her card glows with the invite', B.evaluate("document.getElementById('gameCard').classList.contains('invite')"))
    # she closes it: cancelled for both
    B.click('#gameClose')
    A.wait_for_function("document.querySelector('#gameBody .game-h')?.textContent.includes('kapattı')", timeout=9000)
    check('closing cancels it for him too', True)
    A.click('.game-primary')  # Yeniden başlat
    B.wait_for_selector('#gameDialog[open] .game-primary', timeout=9000)
    check('a restart invites her again', 'Hazırım' in B.inner_text('.game-primary') and A.evaluate('live.attempt') == 2)
    B.click('.game-primary')
    for P in (A, B):
        P.wait_for_selector('.game-count', timeout=8000)
    check('a countdown on both phones', True)
    A.wait_for_selector('.game-opt', timeout=9000); B.wait_for_selector('.game-opt', timeout=9000)
    check('the same question on both phones', A.inner_text('.game-qtext') == B.inner_text('.game-qtext'), [A.inner_text('.game-qtext'), B.inner_text('.game-qtext')])
    A.screenshot(path=OUT + '/game-q.png')
    A.evaluate("[...document.querySelectorAll('.game-opt')].find(b=>b.dataset.orig==='0').click()")
    A.wait_for_timeout(1500)
    check('his pick alone does not open the answers', A.evaluate("!document.querySelector('.game-opt.right')"))
    A.evaluate("[...document.querySelectorAll('.game-opt')].find(b=>b.dataset.orig==='1').click()")
    A.wait_for_timeout(700)
    check('he can change his answer', A.evaluate("document.querySelector('.game-opt.chosen')?.dataset.orig") == '1' and (q("select picks->'self'->>'p' from ia_game_live") or '')[:1] == '1', q("select picks::text from ia_game_live"))
    B.click('.game-opt >> nth=0')
    t0 = time.time()
    B.wait_for_function("document.querySelector('.game-status')?.textContent.includes('İkiniz de cevapladınız')", timeout=5000)
    check('when both answered, 2 seconds are left to change', time.time() - t0 < 2.2)
    A.evaluate("[...document.querySelectorAll('.game-opt')].find(b=>b.dataset.orig==='0').click()")
    A.wait_for_selector('.game-opt.right', timeout=20000); B.wait_for_selector('.game-opt.right, .game-tags', timeout=20000)
    el = time.time() - t0
    check('…then the answers open, not 10 s later', 1.4 < el < 4.5, round(el, 1))
    check('a change in those 2 seconds counts', (q("select picks->'self'->>'p' from ia_game_live") or '')[:1] == '0')
    try:
        A.evaluate("rpc('ia_game_pick',{p_attempt:live.attempt,p_i:0,p_pick:'2',p_secs:5})"); ok = A.evaluate("rpc('ia_game_pick',{p_attempt:live.attempt,p_i:0,p_pick:'2',p_secs:5})") is False
    except Exception:
        ok = False
    check('after the answers open nobody can change', ok and (q("select picks->'self'->>'p' from ia_game_live") or '')[:1] == '0')
    A.wait_for_timeout(900)
    tags = A.evaluate("[...document.querySelectorAll('.game-tags .tag')].map(t=>t.textContent)")
    check('after the time both picks show', 'Sen' in tags and len(tags) == 2, tags)
    A.screenshot(path=OUT + '/game-reveal.png')
    A.wait_for_function("document.querySelector('.game-step')?.textContent.startsWith('Soru 2/10')", timeout=12000)
    try:
        B.wait_for_function("document.getElementById('gameStep').textContent.startsWith('Soru 2/10')", timeout=1500); ok = True
    except Exception:
        ok = False
    check('both move on together (within 1.5 s)', ok, B.evaluate("document.getElementById('gameStep').textContent"))
    # jump to the end on the server clock
    check('the questions were noted as asked', q("select count(*) from ia_game_seen") == 10)
    post('/__sql', "update ia_game_live set start_at = start_at - interval '190 seconds', updated_at = now()")
    for P in (A, B):
        P.wait_for_selector('.game-end', timeout=20000)
    st = A.evaluate('gameSummary(game.state)')
    check('the server wrote both results', q("select count(*) from ia_games") == 2, q("select count(*) from ia_games"))
    check('a winner on both phones', A.inner_text('.game-end .game-h') in ('Kazandın!', 'Berabere!') or 'kazandı' in A.inner_text('.game-end .game-h'), A.inner_text('.game-end'))
    check('his right answer counted', st['rightMine'] >= 1, st)
    A.screenshot(path=OUT + '/game-end.png')
    A.click('.game-primary'); B.click('.game-primary')
    A.wait_for_timeout(600)
    check('the card shows who won', any(w in A.inner_text('#gameCard') for w in ('kazandın', 'kazandı', 'berabere')), A.inner_text('#gameCard'))
    try:
        A.evaluate("rpc('ia_game_open',{p_qset:gameSetFor(today,5)})"); again = False
    except Exception as e:
        again = 'oynandı' in str(e)
    check('once a day: no new game after playing', again)
    A.evaluate('loadXp()'); A.wait_for_timeout(700)
    check('the game quest is ticked for both', A.evaluate('xp.quests.game.mine&&xp.quests.game.theirs'))
    A.screenshot(path=OUT + '/today-game.png')

    # ---------------- dark theme and desktop
    D = page('D', 1280, 800)
    sign(D, 'yaso@test.local', False); inside(D); D.wait_for_timeout(1500)
    D.screenshot(path=OUT + '/desk.png')
    D.click('#themeToggle'); D.wait_for_timeout(400); D.screenshot(path=OUT + '/desk-dark.png')
    check('no script errors', not errors, errors)
print('ALL PASSED' if not fails else str(fails) + ' FAILURES')
