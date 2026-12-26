"""Güncelleme 21 testleri: dokunuşlar, Unutma beni, anı haritası, uygulama kilidi."""
import json, time, urllib.request, os
from playwright.sync_api import sync_playwright

SITE = 'http://gunluk.example:8765/cloud.html'
OUT = '/home/claude/ia/test/shots21'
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
        p.on('console', lambda m: errors.append(name + ' console ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text and 'ERR_' not in m.text else None)
        p.goto(SITE); p.wait_for_function('typeof mediaReady!=="undefined"&&mediaReady')
        return p
    def sign(p, email, register):
        if register != p.evaluate('registering'): p.click('#authToggle')
        p.fill('#authEmail', email); p.fill('#authPassword', 'deneme-parola-1'); p.click('#authSubmit')
    def inside(p):
        p.wait_for_function('typeof ready!=="undefined"&&ready&&cloudStatus?.member&&document.getElementById("gate").hidden', timeout=15000)
        p.evaluate('for(const d of document.querySelectorAll("dialog[open]"))if(d.id!=="lockScreen")d.close()')
    def reload(p):
        p.reload(); p.wait_for_function('typeof mediaReady!=="undefined"&&mediaReady'); inside(p); p.wait_for_timeout(800)

    A = page('A')
    sign(A, 'yaso@test.local', True); A.wait_for_selector('#createSpace:visible'); A.click('#createSpace'); inside(A)
    code = A.evaluate('cloudStatus.invite')
    B = page('B')
    sign(B, 'ceren@test.local', True); B.wait_for_selector('#joinCode:visible'); B.fill('#joinCode', code); B.click('#joinSubmit'); inside(B)
    reload(A)
    for P, n in ((A, 'Yaso'), (B, 'Ceren')):
        P.evaluate(f"rpc('ia_profile_set',{{p_name:'{n}',p_birthday:null}}).catch(()=>{{}})")
    check('both in one journal', A.evaluate('cloudStatus.together') and B.evaluate('cloudStatus.together'))

    # ---------------- touches
    A.wait_for_selector('#touchCard:visible', timeout=8000)
    check('the touch card is on Bugün with four touches', A.evaluate('document.querySelectorAll("#touchRow .touch-btn").length') == 4)
    A.screenshot(path=OUT + '/today.png')
    t0 = time.time()
    A.click('#touchRow .touch-btn[data-k=hug]')
    B.wait_for_selector('#touchShow:not([hidden])', timeout=9000)
    check('she sees his hug within moments', time.time() - t0 < 4, round(time.time() - t0, 1))
    check('…with words and hearts', 'sarıldı' in B.inner_text('#touchText') and B.evaluate('document.querySelectorAll("#touchHearts .heart").length') >= 10, B.inner_text('#touchText'))
    B.screenshot(path=OUT + '/touch.png')
    A.wait_for_timeout(1000)
    check('the hug is in her bell too', q("select count(*) from ia_inbox i join auth.users u on u.id=i.user_id where u.email='ceren@test.local' and i.kind='touch'") == 1)
    B.click('#touchBack .touch-btn[data-k=kiss]')
    A.wait_for_selector('#touchShow:not([hidden])', timeout=9000)
    check('she answers with a kiss from the same screen', 'öpücük' in A.inner_text('#touchText'), A.inner_text('#touchText'))
    A.click('#touchShow'); B.wait_for_timeout(300)
    check('a tap closes it', A.evaluate("document.getElementById('touchShow').hidden"))
    B.evaluate("hideTouch()")
    # inside the open chat
    B.click('#navChat'); B.wait_for_function('document.getElementById("chatSheet").open')
    check('the chat has the touch row', B.evaluate('document.querySelectorAll("#chatTouch .touch-btn").length') == 4)
    A.click('#navChat'); A.wait_for_function('document.getElementById("chatSheet").open')
    A.click('#chatTouch .touch-btn[data-k=think]')
    B.wait_for_selector('#touchShow:not([hidden])', timeout=9000)
    check('a touch shows even over the open chat', B.evaluate("document.getElementById('touchShow').closest('dialog')?.id==='chatSheet'"))
    B.screenshot(path=OUT + '/touch-chat.png')
    B.evaluate("hideTouch()"); A.click('#chatClose'); B.click('#chatClose')
    reload(B)
    B.wait_for_timeout(1200)
    check('an old touch is not shown twice after a reload', B.evaluate("document.getElementById('touchShow').hidden"))

    # ---------------- Unutma beni
    A.click('#togetherTab'); A.wait_for_timeout(300)
    A.evaluate("[...document.querySelectorAll('#togetherPane .seg')].find(b=>b.textContent==='Unutma beni').click()")
    A.wait_for_selector('#aboutCard:visible', timeout=8000)
    check('Unutma beni has its own part in Birlikte', True)
    check('her list is empty and he can ask her', 'doldurmadı' in A.inner_text('#aboutTheirs'))
    A.click('#aboutTheirs .action'); A.wait_for_timeout(1000)
    check('the ask reaches her', q("select count(*) from ia_inbox i join auth.users u on u.id=i.user_id where u.email='ceren@test.local' and i.kind='aboutAsk'") == 1)
    B.click('#togetherTab'); B.evaluate("[...document.querySelectorAll('#togetherPane .seg')].find(b=>b.textContent==='Unutma beni').click()")
    B.click('#aboutSeg [data-k=mine]')
    B.fill('#aboutMine .about-field:has-text("Çiçek") input', 'Papatya')
    B.fill('#aboutMine .about-field:has-text("Üst beden") input', 'S')
    B.fill('#aboutMine .about-add input', 'Polaroid makinesi'); B.click('#aboutMine .about-add button')
    B.wait_for_function("document.getElementById('aboutStatus').textContent.includes('Kaydedildi')", timeout=8000)
    check('her list saves by itself', q("select data->>'cicek' from ia_about where person=(select person from ia_members m join auth.users u on u.id=m.user_id where u.email='ceren@test.local')") == 'Papatya')
    B.screenshot(path=OUT + '/about-mine.png')
    A.wait_for_function("document.getElementById('aboutTheirs').innerText.includes('Papatya')", timeout=9000)
    check('he sees it without a reload', 'Polaroid' in A.inner_text('#aboutTheirs') and 'S' in A.inner_text('#aboutTheirs'))
    A.screenshot(path=OUT + '/about-theirs.png')
    A.click('#aboutSeg [data-k=notes]')
    A.fill('#aboutNotes textarea', 'Sahildeki kafenin çikolatalı kekini çok sevdi'); A.click('#aboutNotes .action')
    A.wait_for_function("document.querySelectorAll('#aboutNotes .about-notes li').length===1", timeout=8000)
    check('his private note is kept', True)
    leak = B.evaluate("rpc('ia_about_get').then(r=>JSON.stringify(r))")
    check('she cannot see his private notes', 'çikolatalı' not in leak, leak)

    # ---------------- the map
    A.click('#skyTab'); A.wait_for_timeout(300)
    A.evaluate("[...document.querySelectorAll('#skyPane .seg')].find(b=>b.textContent==='Harita').click()")
    A.wait_for_selector('#mapCard:visible', timeout=8000)
    A.wait_for_function('window.L&&mapObj', timeout=10000)
    check('the map loads from the app itself', A.evaluate("!!document.querySelector('#mapBox.leaflet-container')"))
    A.evaluate("openPlace({lat:-8.8291,lng:115.0849,name:''})")
    A.wait_for_selector('#placeDialog[open] #placeName:visible')
    A.fill('#placeName', 'Uluwatu'); A.fill('#placeNote', 'İlk gün batımımız')
    A.set_input_files('#placePicInput', '/home/claude/ia/test/foto-yer.jpg')
    A.wait_for_timeout(300)
    check('a photo can be picked for the place', A.evaluate("document.querySelectorAll('#placePics img').length") == 1)
    A.screenshot(path=OUT + '/place-dialog.png')
    A.click('#placeSave')
    A.wait_for_function("places.length===1&&!document.getElementById('placeDialog').open", timeout=8000)
    check('a place is saved and listed', 'Uluwatu' in A.inner_text('#placeList'))
    check('…with a heart pin on the map', A.evaluate("document.querySelectorAll('#mapBox .heart-pin').length") == 1)
    check('the photo is stored with the place', A.evaluate("places[0].photos.length") == 1 and q("select count(*) from storage.objects where bucket_id='ia-media'") >= 1)
    check('the map uses OpenStreetMap tiles', 'tile.openstreetmap.org' in (A.evaluate("document.querySelector('#mapBox .leaflet-tile')?.src||''")))
    A.evaluate("placeMarkers.get(places[0].id).fire('click')")
    A.wait_for_function("document.getElementById('placeView').open&&document.querySelector('#pvBody .pv-gallery img')?.src?.startsWith('blob:')", timeout=8000)
    check('tapping the heart opens a card with the photo', 'Uluwatu' in A.inner_text('#pvTitle') and 'gün batımımız' in A.inner_text('#pvBody'))
    A.screenshot(path=OUT + '/place-popup.png')
    A.click('#pvBody .pv-gallery img')
    check('a photo opens big inside the card', A.evaluate("!!document.querySelector('#placeView .photo-zoom')"))
    A.click('#placeView .photo-zoom')
    check('tapping the big photo closes it', A.evaluate("!document.querySelector('.photo-zoom')"))
    A.click('#pvBody .pv-gallery img'); A.keyboard.press('Escape')
    A.wait_for_timeout(300)
    check('closing the card leaves no big photo behind', A.evaluate("!document.querySelector('.photo-zoom')"))
    A.wait_for_timeout(800)
    body = q("select body from ia_inbox i join auth.users u on u.id=i.user_id where u.email='ceren@test.local' and i.kind='place' order by i.id desc limit 1") or ''
    check('she is told about the new place', 'Uluwatu' in body and '1 fotoğrafla' in body, body)
    A.evaluate("rpc('ia_place_add',{p_day:today,p_name:'Galata Kulesi',p_lat:41.0256,p_lng:28.9741,p_note:''}).then(r=>{places=r;renderPlaces()})")
    A.wait_for_timeout(800)
    A.screenshot(path=OUT + '/map.png')
    B.click('#skyTab'); B.evaluate("[...document.querySelectorAll('#skyPane .seg')].find(b=>b.textContent==='Harita').click()")
    B.wait_for_function("places.length===2", timeout=9000)
    check('she sees both places without a reload', 'Galata' in B.inner_text('#placeList'))
    B.wait_for_function("document.querySelector('#placeList .pr-thumb img')?.src?.startsWith('blob:')", timeout=9000)
    check('she sees his photo too', True)
    pid = A.evaluate("places.find(p=>p.name==='Uluwatu').id")
    B.wait_for_function(f"typeof placeMarkers!=='undefined'&&placeMarkers.has({pid})", timeout=9000)
    B.evaluate(f"placeMarkers.get({pid}).fire('click')")
    B.wait_for_selector('#pvBody .pv-add input', state='attached', timeout=5000)
    B.set_input_files('#pvBody .pv-add input', '/home/claude/ia/test/foto-yer.jpg')
    A.wait_for_function(f"(places.find(p=>p.id==={pid})?.photos||[]).length===2", timeout=12000)
    check('she can add a photo to his place and he sees it', True)
    B.wait_for_function("document.querySelectorAll('#pvBody .pv-gallery img').length===2", timeout=8000)
    check('her open card shows both photos', 'Onun eklediği' in B.inner_text('#pvSub'))
    A.wait_for_timeout(800)
    body = q("select body from ia_inbox i join auth.users u on u.id=i.user_id where u.email='yaso@test.local' and i.kind='place' order by i.id desc limit 1") or ''
    check('he is told about her photo', 'Uluwatu' in body and '1 fotoğraf ekledi' in body, body)
    check('only her own photo has a trash button', B.evaluate("document.querySelectorAll('#pvBody .pv-trash').length") == 1)
    B.screenshot(path=OUT + '/place-view.png')
    B.click('#pvBody .pv-trash')
    check('the trash asks first', B.is_visible('#pvAsk') and 'Geri alınamaz' in B.inner_text('#pvAsk'))
    B.screenshot(path=OUT + '/place-ask.png')
    B.click('#pvAskNo')
    check('“Vazgeç” keeps it', not B.is_visible('#pvAsk') and B.evaluate("document.querySelectorAll('#pvBody .pv-slide').length") == 2)
    B.click('#pvBody .pv-trash'); B.click('#pvAskYes')
    A.wait_for_function(f"(places.find(p=>p.id==={pid})?.photos||[]).length===1", timeout=12000)
    check('“Sil” deletes it for both', B.evaluate("document.querySelectorAll('#pvBody .pv-slide').length") == 1)
    other = A.evaluate(f"places.find(p=>p.id==={pid}).photos[0].p")
    try:
        B.evaluate(f"rpc('ia_place_photo_delete',{{p_id:{pid},p_path:'{other}'}})"); ok = False
    except Exception as e:
        ok = 'kendi' in str(e)
    check('she cannot delete his photo', ok)
    check('the nightly sweep keeps map photos', q(f"select count(*) from jsonb_array_elements(public.ia_store_orphans()) e where e#>>'{{}}' = '{other}'") == 0)
    B.click('#pvClose')
    try:
        B.evaluate(f"rpc('ia_place_delete',{{p_id:{A.evaluate('places[0].id')}}})"); ok = False
    except Exception as e:
        ok = 'kendi' in str(e)
    check('she cannot delete his place', ok)
    A.evaluate("rpc('ia_place_delete',{p_id:places.find(p=>p.name==='Galata Kulesi').id}).then(r=>{places=r;renderPlaces()})")
    B.wait_for_function("places.length===1", timeout=9000)
    check('his deleting reaches her too', True)
    for bad in ["{p_day:today,p_name:'',p_lat:1,p_lng:1}", "{p_day:today,p_name:'x',p_lat:200,p_lng:1}"]:
        try:
            A.evaluate(f"rpc('ia_place_add',{bad})"); ok = False
        except Exception:
            ok = True
        check('a bad place is refused ' + bad, ok)

    # ---------------- the lock
    A.click('#profileTab'); A.wait_for_timeout(300)
    check('the lock card is in the profile', A.is_visible('#lockCard') and 'kapalı' in A.inner_text('#lockState'))
    A.click('#lockActions .action'); A.wait_for_selector('#lockScreen[open]')
    for d in '1234': A.click(f'#lockPad .lk:text-is("{d}")')
    A.wait_for_timeout(300)
    for d in '1234': A.click(f'#lockPad .lk:text-is("{d}")')
    A.wait_for_timeout(400)
    check('a PIN is set in two steps', A.evaluate("!!lockGet()&&!document.getElementById('lockScreen').open"))
    check('the PIN itself is not stored', '1234' not in A.evaluate("localStorage.getItem('ikimize-ait-kilit')"))
    A.reload(); A.wait_for_selector('#lockScreen[open]', timeout=10000)
    hidden = A.evaluate("getComputedStyle(document.querySelector('main')).visibility")
    check('after reopening the app it is locked and the page is hidden', hidden == 'hidden', hidden)
    A.screenshot(path=OUT + '/lock.png')
    for d in '1111': A.click(f'#lockPad .lk:text-is("{d}")')
    A.wait_for_timeout(300)
    check('a wrong PIN says so', 'yanlış' in A.inner_text('#lockMsg'))
    for d in '1234': A.click(f'#lockPad .lk:text-is("{d}")')
    A.wait_for_timeout(400)
    check('the right PIN opens it', A.evaluate("!document.getElementById('lockScreen').open&&!document.documentElement.classList.contains('ia-locked')"))
    A.wait_for_function('typeof ready!=="undefined"&&ready', timeout=10000)
    # leaving and coming back locks again
    A.evaluate("lockHiddenAt=Date.now()-5000;Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});document.dispatchEvent(new Event('visibilitychange'))")
    A.wait_for_timeout(300)
    check('coming back to the app asks again', A.evaluate("document.getElementById('lockScreen').open"))
    for d in '1234': A.click(f'#lockPad .lk:text-is("{d}")')
    A.wait_for_timeout(400)
    # Face ID / fingerprint through a virtual authenticator
    cdp = A.context.new_cdp_session(A)
    cdp.send('WebAuthn.enable')
    cdp.send('WebAuthn.addVirtualAuthenticator', {'options': {'protocol': 'ctap2', 'transport': 'internal', 'hasResidentKey': False, 'hasUserVerification': True, 'isUserVerified': True}})
    A.click('#profileTab'); A.evaluate('renderLockCard()'); A.wait_for_timeout(500)
    A.click('#lockActions button:has-text("Face ID")'); A.wait_for_timeout(1200)
    check('Face ID / fingerprint can be added', A.evaluate("!!lockGet().bio"), A.inner_text('#lockStatus'))
    A.evaluate("lockHiddenAt=Date.now()-5000;document.dispatchEvent(new Event('visibilitychange'))")
    A.wait_for_selector('#lockScreen[open]')
    A.click('#lockPad .lk.bio'); A.wait_for_timeout(1200)
    check('…and opens the lock', A.evaluate("!document.getElementById('lockScreen').open"))
    A.click('#lockActions button:has-text("Kilidi kaldır")')
    for d in '1234': A.click(f'#lockPad .lk:text-is("{d}")')
    A.wait_for_timeout(400)
    check('the lock can be removed with the PIN', A.evaluate("!lockGet()"))
    A.screenshot(path=OUT + '/lock-card.png')

    # ---------------- Messages is a plain page of its own; tapping the box focuses it at once
    A.evaluate("scrollTo(0,400)")
    A.click('#navChat'); A.wait_for_function('document.getElementById("chatSheet").open'); A.wait_for_timeout(800)
    own = A.evaluate("""(()=>{const c=document.getElementById('chatSheet');const r=c.getBoundingClientRect();return {modal:c.matches(':modal'),parent:c.parentElement.tagName,pos:getComputedStyle(c).position,main:getComputedStyle(document.querySelector('main')).visibility,top:Math.round(r.top),h:Math.round(r.height),win:innerHeight,y:scrollY,vvt:getComputedStyle(document.documentElement).getPropertyValue('--vvt').trim()}})()""")
    check('Messages is a plain page of its own at the top, nothing fixed or shifted', own['modal'] is False and own['parent'] == 'BODY' and own['pos'] == 'fixed' and own['main'] == 'hidden' and own['top'] == 0 and own['h'] == own['win'] and own['y'] == 0 and own['vvt'] in ('', '0px'), own)
    A.click('#loveText')
    check('tapping the box focuses it at once', A.evaluate("document.activeElement.id") == 'loveText')
    kb = A.evaluate("""(()=>{
      const real=window.visualViewport,root=document.documentElement,out=[],v=()=>getComputedStyle(root).getPropertyValue('--vvh').trim()+'/'+getComputedStyle(root).getPropertyValue('--vvt').trim();
      Object.defineProperty(window,'visualViewport',{configurable:true,value:{height:500,offsetTop:0,addEventListener(){}}});
      fitChat();out.push(v(),Math.round(document.getElementById('loveText').getBoundingClientRect().bottom),Math.round(document.getElementById('chatTitle').getBoundingClientRect().top),Math.round(500-document.getElementById('loveOwn').getBoundingClientRect().bottom));
      Object.defineProperty(window,'visualViewport',{configurable:true,value:{height:500,offsetTop:200,addEventListener(){}}});
      fitChat();out.push(v());
      document.getElementById('loveText').blur();fitChat();out.push(v());
      Object.defineProperty(window,'visualViewport',{configurable:true,value:real});fitChat();
      return out})()""")
    check('while typing: title on top, box right on the keyboard; a slide the phone keeps is followed', kb[0] == '500px/0px' and 480 < kb[1] <= 500 and kb[2] < 40 and kb[3] <= 8 and kb[4] == '500px/200px' and kb[5] == '/0px', kb)
    A.click('#loveText')
    geo = A.evaluate("(()=>{const r=document.getElementById('loveText').getBoundingClientRect();return Math.round(innerHeight-r.bottom)})()")
    check('the box sits at the bottom of the page', 0 < geo < 40, geo)
    A.screenshot(path=OUT + '/chat-own.png')
    A.click('#chatClose')
    A.wait_for_timeout(300)
    check('closing Messages brings the home page back where it was', A.evaluate("getComputedStyle(document.querySelector('main')).visibility") == 'visible' and abs(A.evaluate("scrollY") - 400) < 5, [A.evaluate("scrollY"), A.evaluate("getComputedStyle(document.querySelector('main')).visibility"), A.evaluate("document.documentElement.className")])

    # ---------------- voice notes: Safari labels its audio as video/mp4
    A.click('#navChat'); A.wait_for_function('document.getElementById("chatSheet").open')
    A.evaluate("""(()=>{
      navigator.mediaDevices.getUserMedia=async()=>({getTracks:()=>[{stop(){}}]});
      window.MediaRecorder=class{static isTypeSupported(t){return t==='audio/mp4'}
        constructor(){this.state='inactive'}
        start(){this.state='recording'}
        stop(){this.state='inactive';const b=new Blob([new Uint8Array(4000).fill(65)],{type:'video/mp4'});this.ondataavailable({data:b});this.onstop()}};
    })()""")
    A.wait_for_timeout(4500)
    A.click('#chatVoice'); A.wait_for_timeout(600); A.click('#recSend')
    A.wait_for_function("document.getElementById('loveStatus').textContent.includes('Gönderildi')", timeout=8000)
    head = q("select left(media, 24) from ia_messages where kind='voice' order by id desc limit 1") or ''
    check('a voice note from an iPhone is sent as audio', head.startswith('data:audio/mp4;base64,'), head)
    try:
        A.evaluate("rpc('ia_message_put',{p_kind:'voice',p_media:'data:audio/mp4;codecs=mp4a.40.2;base64,AAAA'})"); ok = True
    except Exception as e:
        ok = 'yavaş' in str(e)
    check('the server takes audio with codec details', ok)
    A.wait_for_timeout(4500)
    A.evaluate("$('loveStatus').textContent='Sesli mesaj okunamadı. Tekrar kaydetmeyi dene.'")
    A.wait_for_timeout(6600)
    check('a warning under the message box goes away by itself', A.inner_text('#loveStatus') == '')
    A.click('#chatClose')

    # ---------------- points and dark
    A.evaluate('loadXp()'); A.wait_for_timeout(800)
    check('touches and places bring points', A.evaluate('xp.today') > 0)
    D = page('D', 1280, 800)
    sign(D, 'ceren@test.local', False); inside(D); D.wait_for_timeout(1200)
    D.click('#themeToggle'); D.click('#skyTab'); D.evaluate("[...document.querySelectorAll('#skyPane .seg')].find(b=>b.textContent==='Harita').click()")
    D.wait_for_timeout(1500); D.screenshot(path=OUT + '/desk-map-dark.png')
    check('no script errors', not errors, errors)
print('ALL PASSED' if not fails else str(fails) + ' FAILURES')
