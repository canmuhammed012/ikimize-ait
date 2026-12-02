// The day they count from · pictures in file storage · forgotten password · e-mail change
// Real SQL (local Postgres) behind the gateway stand-in; two signed-in devices.
const {chromium}=require('playwright');
const site='http://gunluk.example:8765/cloud.html';
let failures=0;
const check=(name,ok,extra='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+name+(!ok&&extra?' — '+String(extra).slice(0,400):''))};
const post=(path,text)=>fetch('http://127.0.0.1:8787'+path,{method:'POST',body:text});
const sql=text=>post('/__sql',text);
const q=async text=>(await (await post('/__q',text)).json()).value;
const PASS='deneme-parola-1';
(async()=>{
  await sql("truncate public.ia_spaces cascade; truncate auth.users cascade; truncate storage.objects; truncate public.ia_push, public.ia_notified, public.ia_bank, public.ia_days, public.ia_inbox");
  await sql("create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select (now() at time zone 'Europe/Istanbul')::date $$");
  await post('/__mail','');
  const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server','--unsafely-treat-insecure-origin-as-secure=http://gunluk.example:8765']});
  const errors=[];
  const context=()=>browser.newContext({viewport:{width:1100,height:900},timezoneId:'Europe/Istanbul',locale:'tr-TR'});
  async function open(ctx,name,url=site){
    const page=await ctx.newPage();
    page.on('pageerror',e=>errors.push(name+' PAGEERROR '+e.message));
    page.on('console',m=>{if(m.type()==='error'&&!/Failed to load resource|net::ERR_FAILED/.test(m.text()))errors.push(name+' CONSOLE '+m.text())});
    await page.goto(url);
    await page.waitForFunction(()=>typeof mediaReady!=='undefined'&&mediaReady);
    return page;
  }
  const text=(page,id)=>page.evaluate(i=>document.getElementById(i).textContent,id);
  const inApp=page=>page.waitForFunction(()=>mediaReady&&ready&&cloudStatus?.member&&document.getElementById('gate').hidden);
  const sync=page=>page.evaluate(async()=>{await refresh(false,true);await new Promise(r=>setTimeout(r,80));while(pulling)await new Promise(r=>setTimeout(r,30));cloudPull();await new Promise(r=>setTimeout(r,80));while(pulling)await new Promise(r=>setTimeout(r,30))});
  async function sign(page,email,password,register){
    if(register!==await page.evaluate(()=>registering))await page.click('#authToggle');
    await page.fill('#authEmail',email);await page.fill('#authPassword',password);await page.click('#authSubmit');
  }
  const ctxA=await context(),ctxB=await context();
  let A=await open(ctxA,'A');
  await sign(A,'tilki@test.local',PASS,true);
  await A.waitForSelector('#createSpace:visible');await A.click('#createSpace');await inApp(A);
  const code=await A.evaluate(()=>cloudStatus.invite);
  check('the invite is a code only, no link',await A.evaluate(()=>!document.getElementById('inviteBox').hidden&&/^[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$/.test(document.getElementById('inviteCode').textContent)&&!document.getElementById('inviteBox').querySelector('input')));
  let B=await open(ctxB,'B');
  await sign(B,'tavsan@test.local',PASS,true);
  await B.waitForSelector('#joinCode:visible');
  await B.fill('#joinCode',await A.evaluate(()=>document.getElementById('inviteCode').textContent));await B.click('#joinSubmit');await inApp(B);
  check('the partner joins by typing the code',await B.evaluate(()=>role==='partner'&&cloudStatus.together));
  await sync(A);

  // ------------------------------------------------ the day they count from
  const today=await A.evaluate(()=>today);
  const back=n=>A.evaluate(([d,n])=>new Date(Date.parse(d+'T12:00:00Z')-n*86400000).toISOString().slice(0,10),[today,n]);
  check('before a day is set the card invites to add one',await A.evaluate(()=>!document.getElementById('together').hidden&&document.getElementById('togetherCount').textContent==='Kaç gündür birliktesiniz?'&&document.getElementById('togetherEdit').textContent==='Tarihi ekle'));
  const setDay=async(page,day)=>{await page.click('#togetherTab');await page.click('#togetherEdit');await page.fill('#togetherDay',day);await page.click('#togetherSave')};
  await setDay(A,await back(411));
  await A.waitForFunction(()=>document.getElementById('togetherForm').hidden);
  check('saved: the count shows',(await text(A,'togetherCount'))==='411 gündür birliktesiniz ♡',await text(A,'togetherCount'));
  check('with the next anniversary and the next round day',/^Başlangıç: \d+ \S+ \d{4} · 2\. yıl dönümüne \d+ gün · 500\. güne 89 gün$/.test(await text(A,'togetherNext')),await text(A,'togetherNext'));
  check('stored on the server for the journal',(await q("select to_char(since,'YYYY-MM-DD') from public.ia_spaces"))===await back(411));
  await sync(B);
  check('the partner sees the same count',(await text(B,'togetherCount'))==='411 gündür birliktesiniz ♡',await text(B,'togetherCount'));
  await B.click('#togetherTab');await B.click('#togetherEdit');
  await B.evaluate(()=>{document.getElementById('togetherDay').removeAttribute('max');document.getElementById('togetherDay').value='2999-01-01'});
  await B.click('#togetherSave');
  check('a day in the future is not accepted',(await text(B,'togetherStatus'))==='Bugünden ileri olmayan bir gün seç.',await text(B,'togetherStatus'));
  await B.click('#togetherCancel');
  const twoYears=await A.evaluate(d=>(Number(d.slice(0,4))-2)+d.slice(4),today);
  await setDay(B,twoYears);
  await B.waitForFunction(()=>document.getElementById('togetherForm').hidden);
  check('on the anniversary the card says so',(await text(B,'togetherNext'))==='Bugün 2. yıl dönümünüz. İyi ki ♡'&&await B.evaluate(()=>document.getElementById('together').classList.contains('party')),await text(B,'togetherNext'));
  await setDay(B,await back(300));
  await B.waitForFunction(()=>document.getElementById('togetherForm').hidden);
  check('and on a round day',/^Bugün birlikte 300\. gününüz\. 1\. yıl dönümüne 65 gün\.$/.test(await text(B,'togetherNext')),await text(B,'togetherNext'));
  check('leap-day arithmetic',await A.evaluate(()=>{const a=togetherInfo('2024-02-29','2027-02-28'),b=togetherInfo('2024-02-29','2028-02-28'),c=togetherInfo('2024-02-29','2028-02-29'),d=togetherInfo('2025-06-10','2025-06-10'),e=togetherInfo('2025-12-31','2026-01-01');return a.yearIn===0&&a.years===3&&b.yearIn===1&&b.years===4&&c.yearIn===0&&c.years===4&&d.days===0&&d.yearIn===365&&d.years===1&&e.days===1&&e.yearIn===364}));
  await B.click('#togetherTab');await B.click('#togetherEdit');await B.click('#togetherClear');
  await B.waitForFunction(()=>document.getElementById('togetherForm').hidden);
  check('the counter can be removed again',(await text(B,'togetherCount'))==='Kaç gündür birliktesiniz?'&&(await q("select since is null from public.ia_spaces"))===true);
  await setDay(B,await back(411));
  await B.waitForFunction(()=>document.getElementById('togetherForm').hidden);

  // ------------------------------------------------ pictures in file storage
  const addPhoto=(page,id,caption)=>page.evaluate(async([id,caption])=>{
    const canvas=document.createElement('canvas');canvas.width=canvas.height=64;const g=canvas.getContext('2d');g.fillStyle='#e8547a';g.fillRect(0,0,64,64);g.fillStyle='#fff';g.fillText(caption,4,30);
    const blob=await new Promise(r=>canvas.toBlob(r,'image/jpeg',.9));
    const saved=await cloudPut({id,kind:'photo',day:today,person:role,caption,blob});
    return {size:blob.size,hasBlob:!!saved.blob,rev:saved.blobRev};
  },[id,caption]);
  const p1=await addPhoto(A,'album-1','bir');
  check('a new picture goes to file storage, not into the row',(await q("select (path ~ '^[0-9a-f-]{36}/[0-9a-f-]{36}\\.jpg$' and blob is null)::text from public.ia_records where id='album-1'"))==='true'&&(await q("select count(*)::int from storage.objects"))===1,await q("select coalesce(path,'-')||' '||(blob is null) from public.ia_records where id='album-1'"));
  check('the stored file is the picture itself',(await q("select (metadata->>'size')::int from storage.objects"))===p1.size);
  await sync(B);
  check('the partner gets the picture from storage, byte for byte',await B.evaluate(size=>{const r=media.get('album-1');return !!r&&r.blob instanceof Blob&&r.blob.size===size&&r.blob.type==='image/jpeg'},p1.size),await B.evaluate(()=>JSON.stringify(media.get('album-1'))));
  // file storage unreachable: nothing is lost, the picture travels the old way
  await A.route('**/storage/v1/object/ia-media/**',route=>route.request().method()==='POST'?route.abort():route.continue());
  const p2=await addPhoto(A,'album-2','iki');
  check('if file storage cannot be reached the picture is still saved (inside the row)',(await q("select (path is null and blob like 'data:image/jpeg;base64,%')::text from public.ia_records where id='album-2'"))==='true');
  await A.unroute('**/storage/v1/object/ia-media/**');
  await sync(B);
  check('and still reaches the partner',await B.evaluate(size=>media.get('album-2')?.blob.size===size,p2.size));
  // next visit: the page moves such pictures into storage by itself
  await A.reload();await inApp(A);
  for(let i=0;i<50&&(await q("select (blob is not null)::text from public.ia_records where id='album-2'"))==='true';i++)await new Promise(r=>setTimeout(r,100));
  check('on the next visit the older picture is moved into storage',(await q("select (path is not null and blob is null)::text from public.ia_records where id='album-2'"))==='true'&&(await q("select count(*)::int from storage.objects"))===2);
  const B2=await open(await context(),'B2');
  await sign(B2,'tavsan@test.local',PASS,false);await inApp(B2);await sync(B2);
  check('a fresh device loads both pictures from storage',await B2.evaluate(sizes=>media.get('album-1')?.blob.size===sizes[0]&&media.get('album-2')?.blob.size===sizes[1],[p1.size,p2.size]));
  await B2.context().close();
  // a storage answer that is not the picture is an error, not a broken image
  await B.route('**/storage/v1/object/authenticated/**',route=>route.fulfill({status:400,contentType:'application/json',body:'{"statusCode":"404","error":"not_found"}'}));
  const failed=await B.evaluate(async()=>{try{await storeGet('x/y.jpg');return 'no error'}catch(e){return e.message}});
  await B.unroute('**/storage/v1/object/authenticated/**');
  check('a missing file is reported as such',failed==='Fotoğraf alınamadı. Tekrar dene.',failed);

  // ------------------------------------------------ profile
  check('"Profilim" sits in the menu right after "Birlikte"',await A.evaluate(()=>document.getElementById('togetherTab').nextElementSibling.id==='profileTab'&&!document.getElementById('profileTab').hidden&&document.getElementById('profileTab').textContent==='Profilim'));
  await A.click('#profileTab');
  check('it opens a page with the account card, and sign-out lives only there',await A.evaluate(()=>!document.getElementById('profilePane').hidden&&document.getElementById('togetherPane').hidden&&document.getElementById('profilePane').contains(document.getElementById('accountCard'))&&document.getElementById('profilePane').contains(document.getElementById('profileSignOut'))&&!document.getElementById('cloudBanner').offsetHeight&&document.getElementById('accountInfo').textContent.startsWith('E-posta: tilki@test.local')));
  await A.fill('#profileName','Yaso');await A.fill('#profileBirthday','1990-03-14');await A.click('#profileSave');
  await A.waitForFunction(()=>document.getElementById('profileStatus').textContent==='✓ Profilin kaydedildi.');
  check('the confirmation appears right under the save button',await A.evaluate(()=>{const s=document.getElementById('profileStatus').getBoundingClientRect(),b=document.getElementById('profileSave').getBoundingClientRect();return s.top>=b.bottom-1&&s.top-b.bottom<40&&document.getElementById('profileSave').textContent==='Profili kaydet'}));
  check('name and birthday are kept, the name shows on the top line',await A.evaluate(()=>cloudStatus.name==='Yaso'&&cloudStatus.birthday==='1990-03-14'&&document.getElementById('profileName').value==='Yaso')&&(await q("select name||' '||birthday from public.ia_members where person='self'"))==='Yaso 1990-03-14');
  await B.click('#profileTab');
  await B.waitForFunction(()=>document.getElementById('partnerInfo').textContent.includes('Yaso'),null,{timeout:8000}).catch(()=>{});
  check('the partner sees it on opening the profile page, without reloading',/^Partnerin: Yaso · doğum günü 14 Mart \((\d+ gün kaldı|bugün 🎂)\)\./.test(await text(B,'partnerInfo')),await text(B,'partnerInfo'));
  check('backup and restore sit on the profile page, not under "Birlikte"',await B.evaluate(()=>{const card=document.getElementById('exportJournal').closest('section');return document.getElementById('profilePane').contains(card)&&!document.getElementById('togetherPane').contains(card)&&card.offsetHeight>0}));
  check('the partner has the same sign-out on the profile page',await B.evaluate(()=>document.getElementById('profileSignOut').textContent==='Çıkış yap'&&typeof document.getElementById('profileSignOut').onclick==='function'));
  // ------------------------------------------------ the bell
  check('the bell sits in the header with no badge while nothing is new',await B.evaluate(()=>{const b=document.getElementById('bell');return !b.hidden&&b.offsetWidth>=44&&document.getElementById('bellCount').hidden&&b.closest('header')!==null}));
  await sql("select public.ia_push_plan((select id from auth.users where email='tilki@test.local'), 'capsule'); select public.ia_push_plan((select id from auth.users where email='tilki@test.local'), 'flow')");
  await sync(B);
  check('new notices show as a count on the bell',await B.evaluate(()=>!document.getElementById('bellCount').hidden&&document.getElementById('bellCount').textContent==='2'));
  await B.click('#bell');
  await B.waitForSelector('#inboxList .inbox-item');
  check('the list shows them newest first, marked new, with when',await B.evaluate(()=>{const rows=[...document.querySelectorAll('#inboxList .inbox-item')];return rows.length===2&&rows[0].textContent.startsWith('Partnerin bugünün sayfasını tamamladı. Sıra sende ♡')&&rows[0].textContent.endsWith('az önce')&&rows.every(r=>r.classList.contains('new'))&&document.getElementById('bell').getAttribute('aria-expanded')==='true'}),await text(B,'inboxList'));
  await B.waitForFunction(()=>document.getElementById('bellCount').hidden);
  check('opening the list clears the count',(await q("select count(*)::int from public.ia_inbox where read_at is null"))===0);
  await B.click('#inboxList .inbox-item:nth-child(2)');
  check('tapping the capsule notice opens "Birlikte" at the capsules and closes the list',await B.evaluate(()=>{const r=document.getElementById('capsuleSection').getBoundingClientRect();return !document.getElementById('togetherPane').hidden&&document.getElementById('inbox').hidden&&r.top<innerHeight&&r.bottom>0}));
  await B.click('#bell');await B.waitForSelector('#inboxList .inbox-item');
  check('seen notices stay listed, no longer marked new',await B.evaluate(()=>[...document.querySelectorAll('#inboxList .inbox-item')].every(r=>!r.classList.contains('new'))));
  await B.click('#inboxList .inbox-item:nth-child(1)');
  check('tapping "page finished" opens "Yanıtlarımız"',await B.evaluate(()=>!document.getElementById('responsesPane').hidden));
  await B.click('#bell');await B.keyboard.press('Escape');
  check('Escape closes the list',await B.evaluate(()=>document.getElementById('inbox').hidden&&document.activeElement.id==='bell'));
  const T=await open(ctxB,'T',site+'#bildirim=birthday');
  await inApp(T);
  check('a tapped push notification opens the app on its page',await T.evaluate(()=>location.hash===''&&!document.getElementById('profilePane').hidden));
  await T.close();
  await A.click('#bell');await A.waitForFunction(()=>!document.getElementById('inboxList').textContent.startsWith('Yükleniyor'));
  check('an empty list says so',(await text(A,'inboxList')).startsWith('Henüz bildirim yok.'));
  await A.click('#todayTab');
  check('a tap elsewhere closes the list',await A.evaluate(()=>document.getElementById('inbox').hidden));

  // ------------------------------------------------ e-mail change
  await A.click('#profileTab');
  await A.evaluate(()=>{for(const part of document.querySelectorAll('#accountCard details'))part.open=true});
  await A.fill('#newEmail','tavsan@test.local');await A.click('#emailForm button');
  await A.waitForFunction(()=>document.getElementById('emailStatus').textContent!=='');
  check("someone else's address is refused",(await text(A,'emailStatus'))==='Bu e-postayla zaten bir hesap var. Giriş yapmayı dene.',await text(A,'emailStatus'));
  await A.fill('#newEmail','Tilki.Yeni@test.local');await A.click('#emailForm button');
  await A.waitForFunction(()=>document.getElementById('emailStatus').textContent.startsWith('E-postan güncellendi'));
  check('new address is shown on the account card and kept in the session',(await text(A,'accountInfo')).includes('tilki.yeni@test.local')&&await A.evaluate(()=>readSession().user.email==='tilki.yeni@test.local'),await text(A,'accountInfo'));

  // ------------------------------------------------ forgotten password
  await A.click('#profileTab');await A.click('#profileSignOut');
  await A.waitForFunction(()=>typeof mediaReady!=='undefined'&&mediaReady&&!document.getElementById('gate').hidden);
  check('the sign-in screen offers "Şifremi unuttum"',await A.evaluate(()=>!document.getElementById('authForgot').hidden&&document.getElementById('recoverForm').hidden));
  await A.fill('#authEmail','tilki.yeni@test.local');
  await A.click('#authForgot');
  check('the address typed so far is carried over',await A.evaluate(()=>!document.getElementById('recoverForm').hidden&&document.getElementById('authForm').hidden&&document.getElementById('recoverEmail').value==='tilki.yeni@test.local'&&document.getElementById('gateTitle').textContent==='Şifreni sıfırla'));
  await post('/__mail','baska@test.local');
  await A.click('#recoverSubmit');
  await A.waitForFunction(()=>document.getElementById('gateStatus').textContent!=='');
  check('if the mailer may not write to that address, the page says so plainly',(await text(A,'gateStatus'))==='Sıfırlama postası şu an bu adrese gönderilemiyor. Günlüğü kuran kişiye haber ver.',await text(A,'gateStatus'));
  await post('/__mail','');
  await A.click('#recoverSubmit');
  await A.waitForFunction(()=>!document.getElementById('authForm').hidden);
  check('asking for the link returns to sign-in with what to do next',(await text(A,'gateStatus')).startsWith('Bu adresle bir hesap varsa sıfırlama bağlantısı yola çıktı.'),await text(A,'gateStatus'));
  const link=await (await post('/__recover','tilki.yeni@test.local')).json();
  await A.close();
  // the link in the mail opens the site with a short-lived sign-in in the address
  A=await open(ctxA,'A',site+'#access_token='+link.access_token+'&expires_in=3600&refresh_token='+link.refresh_token+'&token_type=bearer&type=recovery');
  await A.waitForFunction(()=>!document.getElementById('resetForm').hidden,null,{timeout:8000});
  check('the link opens "Yeni şifreni belirle", and the sign-in leaves the address bar',await A.evaluate(()=>location.hash===''&&document.getElementById('gateTitle').textContent==='Yeni şifreni belirle'&&document.getElementById('authForm').hidden&&document.getElementById('gateHint').textContent.includes('tilki.yeni@test.local')));
  check('the journal stays closed until a new password is set',await A.evaluate(()=>document.querySelector('.shell').classList.contains('gated')&&!cloudStatus));
  await A.fill('#resetPassword','yepyeni-parola-9');await A.click('#resetSubmit');
  await inApp(A);
  check('after setting it the journal opens',await A.evaluate(()=>role==='self'&&media.has('album-1')||role==='self'));
  await A.reload();await inApp(A);
  check('and it does not ask again on the next load',await A.evaluate(()=>document.getElementById('resetForm').hidden));
  await A.click('#profileTab');await A.click('#profileSignOut');
  await A.waitForFunction(()=>typeof mediaReady!=='undefined'&&mediaReady&&!document.getElementById('gate').hidden);
  await sign(A,'tilki.yeni@test.local',PASS,false);
  await A.waitForFunction(()=>document.getElementById('gateStatus').textContent!=='');
  check('the forgotten password no longer works',(await text(A,'gateStatus'))==='E-posta ya da şifre hatalı.');
  await sign(A,'tilki.yeni@test.local','yepyeni-parola-9',false);await inApp(A);
  check('the new address and the new password sign in',await A.evaluate(()=>role==='self'&&document.getElementById('togetherCount').textContent==='411 gündür birliktesiniz ♡'));
  // a link that has expired, or is made up
  const C=await open(await context(),'C',site+'#error=access_denied&error_code=otp_expired&error_description=Email+link+is+invalid+or+has+expired');
  check('an expired link lands on sign-in with an explanation',await C.evaluate(()=>location.hash===''&&!document.getElementById('authForm').hidden&&document.getElementById('gateStatus').textContent.startsWith('Sıfırlama bağlantısı geçersiz ya da süresi dolmuş.')),await text(C,'gateStatus'));
  await C.context().close();
  const D=await (await context()).newPage();
  await D.goto(site+'#access_token=uydurma&expires_in=3600&refresh_token=uydurma&token_type=bearer&type=recovery');
  await D.waitForFunction(()=>typeof mediaReady!=='undefined'&&mediaReady&&location.hash===''&&document.getElementById('gateStatus').textContent!=='',null,{timeout:8000}).catch(()=>{});
  check('a made-up link signs nobody in',await D.evaluate(()=>!readSession()&&!document.getElementById('authForm').hidden&&document.getElementById('gateStatus').textContent.startsWith('Sıfırlama bağlantısı geçersiz')),await D.evaluate(()=>document.getElementById('gateStatus').textContent));
  await D.context().close();
  // an unknown address gets the same answer as a known one
  const E=await open(await context(),'E');
  await E.click('#authForgot');await E.fill('#recoverEmail','kimse@test.local');await E.click('#recoverSubmit');
  await E.waitForFunction(()=>!document.getElementById('authForm').hidden);
  check('the page does not reveal whether an address has an account',(await text(E,'gateStatus')).startsWith('Bu adresle bir hesap varsa'));
  // local (try-alone) mode, only reachable off the public address, keeps its own day
  await E.goto('http://127.0.0.1:8765/cloud.html');
  await E.waitForFunction(()=>typeof mediaReady!=='undefined'&&mediaReady);
  if(await E.locator('#tryDemo').isVisible())await E.click('#tryDemo');
  await E.waitForFunction(()=>document.getElementById('gate').hidden&&!document.getElementById('together').hidden);
  await E.click('#togetherTab');await E.click('#togetherEdit');await E.fill('#togetherDay',await back(100));await E.click('#togetherSave');
  await E.waitForFunction(()=>document.getElementById('togetherForm').hidden);
  await E.reload();
  await E.waitForFunction(()=>document.getElementById('togetherCount').textContent.includes('gündür'),null,{timeout:8000}).catch(()=>{});
  check('try-alone mode remembers the day on the device',(await text(E,'togetherCount'))==='100 gündür birliktesiniz ♡'&&(await text(E,'togetherNext')).startsWith('Bugün birlikte 100. gününüz.'),await text(E,'togetherCount')+' | '+await text(E,'togetherNext'));
  await E.context().close();
  check('no script errors',errors.length===0,errors.join(' | '));
  await browser.close();
  await sql("truncate public.ia_spaces cascade; truncate auth.users cascade; truncate storage.objects");
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
