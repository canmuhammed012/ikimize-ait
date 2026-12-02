// Accounts + invite code, two devices, against the real SQL (local Postgres + auth stand-in).
const {chromium}=require('playwright');
const fs=require('fs');
const http=require('http');
const site='http://gunluk.example:8765/cloud.html';
let failures=0;
const log=(...a)=>console.log(...a);
const check=(name,ok,extra='')=>{if(!ok)failures++;log((ok?'PASS ':'FAIL ')+name+(extra?' — '+extra:''))};
const sql=text=>fetch('http://127.0.0.1:8787/__sql',{method:'POST',body:text});
const setDay=n=>sql("create or replace function public.ia_today() returns date language sql stable set search_path = public, pg_temp as $$ select (now() at time zone 'Europe/Istanbul')::date + "+n+" $$");
const PASS='deneme-parola-1';

(async()=>{
  // the notification sender, exactly as deployed, runs inside this test process
  process.env.SUPABASE_URL='http://127.0.0.1:8787';
  process.env.SUPABASE_SERVICE_ROLE_KEY='service-role-test';
  globalThis.Deno={env:{get:k=>process.env[k]},serve(){}};
  fs.writeFileSync('/tmp/ia-notify.mjs',fs.readFileSync('/home/claude/backend/ia-notify/index.ts','utf8')+'\nexport { handler };\n');
  const realFetch=globalThis.fetch;
  globalThis.fetch=(url,options)=>realFetch(String(url).replace('https://push.test.local','http://127.0.0.1:8799'),options);
  const {handler}=await import('/tmp/ia-notify.mjs');
  // Tavşan's "phone": real keys, and a push service that decrypts like a device would
  const enc=new TextEncoder();
  const un=t=>new Uint8Array(Buffer.from(t,'base64url'));
  const cat=(...p)=>new Uint8Array(Buffer.concat(p.map(x=>Buffer.from(x))));
  const hk=async(salt,ikm,info,len)=>new Uint8Array(await crypto.subtle.deriveBits({name:'HKDF',hash:'SHA-256',salt,info},await crypto.subtle.importKey('raw',ikm,'HKDF',false,['deriveBits']),len*8));
  const phone=await crypto.subtle.generateKey({name:'ECDH',namedCurve:'P-256'},true,['deriveBits']);
  const phonePublic=new Uint8Array(await crypto.subtle.exportKey('raw',phone.publicKey));
  const phoneAuth=crypto.getRandomValues(new Uint8Array(16));
  const phoneKeys={p256dh:Buffer.from(phonePublic).toString('base64url'),auth:Buffer.from(phoneAuth).toString('base64url')};
  const pushed=[];
  const pushService=http.createServer((req,res)=>{const chunks=[];req.on('data',c=>chunks.push(c));req.on('end',async()=>{
    try{
      const body=new Uint8Array(Buffer.concat(chunks));
      const salt=body.slice(0,16),idlen=body[20],sender=body.slice(21,21+idlen),sealed=body.slice(21+idlen);
      const shared=new Uint8Array(await crypto.subtle.deriveBits({name:'ECDH',public:await crypto.subtle.importKey('raw',sender,{name:'ECDH',namedCurve:'P-256'},false,[])},phone.privateKey,256));
      const ikm=await hk(phoneAuth,shared,cat(enc.encode('WebPush: info\0'),phonePublic,sender),32);
      const aes=await crypto.subtle.importKey('raw',await hk(salt,ikm,enc.encode('Content-Encoding: aes128gcm\0'),16),'AES-GCM',false,['decrypt']);
      const plain=new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:await hk(salt,ikm,enc.encode('Content-Encoding: nonce\0'),12)},aes,sealed));
      pushed.push(JSON.parse(new TextDecoder().decode(plain.slice(0,plain.lastIndexOf(2)))));
      res.writeHead(201);res.end();
    }catch(e){pushed.push({error:String(e)});res.writeHead(400);res.end()}
  })});
  await new Promise(r=>pushService.listen(8799,'127.0.0.1',r));
  await sql('truncate public.ia_push, public.ia_config, public.ia_notified');
  await sql('truncate public.ia_spaces cascade; truncate auth.users cascade; truncate storage.objects');
  const bankFile=JSON.parse(require('fs').readFileSync('/home/claude/build/bank.json','utf8'));
  const applyBank=data=>sql('select public.ia_bank_apply($bank$'+JSON.stringify(data)+'$bank$::jsonb)');
  await sql('truncate public.ia_bank, public.ia_days');
  await applyBank(bankFile);
  await setDay(0);
  const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server','--unsafely-treat-insecure-origin-as-secure=http://gunluk.example:8765']});
  const errors=[];
  async function device(name,url=site,opts={}){
    const {fakePush,...contextOptions}=opts;
    const ctx=await browser.newContext({viewport:{width:1100,height:900},acceptDownloads:true,...contextOptions});
    await ctx.route('**/functions/v1/ia-notify',async route=>{
      const request=route.request();
      const response=await handler(new Request('http://fn/',{method:request.method(),headers:request.headers(),body:request.method()==='POST'?request.postData():undefined}));
      await route.fulfill({status:response.status,headers:Object.fromEntries(response.headers),body:await response.text()});
    });
    if(fakePush)await ctx.addInitScript(keys=>{
      // stand-ins for the browser's push plumbing (a headless browser has no push service)
      let permission='default';
      window.__sub=null;
      const registration={pushManager:{getSubscription:async()=>window.__sub,subscribe:async options=>{window.__serverKey=new Uint8Array(options.applicationServerKey).length;window.__sub={endpoint:'https://push.test.local/tavsan',toJSON(){return {endpoint:this.endpoint,keys}},unsubscribe:async()=>{window.__sub=null;return true}};return window.__sub}}};
      Object.defineProperty(navigator,'serviceWorker',{value:{register:async()=>registration,getRegistration:async()=>registration,ready:Promise.resolve(registration)},configurable:true});
      window.PushManager=window.PushManager||function(){};
      const fake=function(){};
      fake.requestPermission=async()=>{permission='granted';return permission};
      Object.defineProperty(fake,'permission',{get:()=>permission});
      window.Notification=fake;
    },fakePush);
    const page=await ctx.newPage();
    page.on('pageerror',e=>errors.push(name+' PAGEERROR '+e.message));
    page.on('console',m=>{if(m.type()==='error')errors.push(name+' CONSOLE '+m.text())});
    await page.goto(url);
    await page.waitForFunction(()=>mediaReady);
    return page;
  }
  const text=(page,id)=>page.evaluate(i=>document.getElementById(i).textContent,id);
  const inApp=page=>page.waitForFunction(()=>mediaReady&&ready&&cloudStatus?.member&&document.getElementById('gate').hidden);
  const sync=async page=>{await page.evaluate(async()=>{await refresh();await new Promise(r=>setTimeout(r,80));while(pulling)await new Promise(r=>setTimeout(r,30))})};
  async function sign(page,email,password,register){
    if(register!==await page.evaluate(()=>registering))await page.click('#authToggle');
    await page.fill('#authEmail',email);
    await page.fill('#authPassword',password);
    await page.click('#authSubmit');
  }
  const draw=async(page,sel,pts)=>{
    const box=await page.locator(sel).boundingBox();
    await page.mouse.move(box.x+box.width*pts[0][0],box.y+box.height*pts[0][1]);
    await page.mouse.down();
    for(const [x,y] of pts.slice(1))await page.mouse.move(box.x+box.width*x,box.y+box.height*y,{steps:4});
    await page.mouse.up();
  };
  async function daily(page,a){
    const next=()=>page.click('#flowNext');
    await page.click('[data-mood="'+a.mood+'"]');
    await page.waitForFunction(()=>completedTasks()[0]&&!saving);
    await next();
    await page.fill('#answer',a.answer);await next();
    await page.waitForFunction(()=>flowIndex===2);
    for(const option of a.quiz){await page.click('#quizOptions [data-option="'+option+'"]');await next()}
    await page.waitForSelector('#quizDialog[open]');
    await page.click('#quizDialog button');
    await page.waitForFunction(()=>flowTasks[flowIndex]?.[0]==='note'&&!flowMoving);
    await page.fill('#note',a.note);await next();
    await page.waitForFunction(()=>flowIndex===4);
    await page.setInputFiles('#photoInput','/home/claude/test/photo-exif.jpg');
    await page.waitForFunction(()=>!document.getElementById('framePhoto').hidden);
    await page.fill('#frameCaption',a.caption);
    await next();
    await page.waitForSelector('[data-task="sketch"]:not([hidden])');
    await draw(page,'#paper',[[.2,.3],[.5,.7],[.8,.3]]);
    await next();
    await page.waitForSelector('[data-task="song"]:not([hidden])');
    if(a.song){await page.fill('#song',a.song);await next()}else await page.click('#flowSkip');
    await page.waitForSelector('#flowFinish:not([hidden])');
  }

  // ---- first visit: the gate
  const A=await device('A');
  const gate=await A.evaluate(()=>({gate:!document.getElementById('gate').hidden,nav:getComputedStyle(document.querySelector('.top nav')).display,main:getComputedStyle(document.querySelector('main')).display,title:document.getElementById('gateTitle').textContent}));
  check('a visitor sees only the sign-in gate',gate.gate&&gate.nav==='none'&&gate.main==='none',JSON.stringify(gate));
  await A.screenshot({path:'/home/claude/test/shots/gate-login.png'});
  await sign(A,'tilki@test.local','yanlis-parola',false);
  await A.waitForFunction(()=>document.getElementById('gateStatus').textContent!=='');
  check('wrong password explained',(await text(A,'gateStatus'))==='E-posta ya da şifre hatalı.',await text(A,'gateStatus'));
  await sign(A,'tilki@test.local',PASS,true);
  await A.waitForFunction(()=>!document.getElementById('joinBox').hidden,null,{timeout:15000});
  log('after sign-up:',await text(A,'gateTitle'),'|',await text(A,'gateHint'));
  await A.screenshot({path:'/home/claude/test/shots/gate-join.png'});
  await A.click('#createSpace');
  await inApp(A);
  const code=await A.evaluate(()=>cloudStatus.invite);
  const link=site+'#davet='+code;
  check('creator is Tilki with an invite code and link',await A.evaluate(()=>role)==='self'&&/^[A-Z0-9]{12}$/.test(code)&&await A.evaluate(()=>!document.getElementById('inviteBox').hidden&&!document.getElementById('inviteLink')&&!document.getElementById('copyInvite')&&!document.getElementById('inviteBox').textContent.includes('bağlantı')),code+' '+link);
  log('banner:',await text(A,'cloudText'),'| code shown:',await text(A,'inviteCode'));
  await A.screenshot({path:'/home/claude/test/shots/invite-box.png'});

  // ---- partner opens the invite link, registers, lands in the same journal
  const B=await device('B',link,{fakePush:phoneKeys});
  check('invite link opens sign-up with a hint',await B.evaluate(()=>registering&&location.hash===''&&document.getElementById('gateHint').textContent.startsWith('Bir günlüğe davet edildin')),await text(B,'gateHint'));
  await sign(B,'tilki@test.local',PASS,true);
  await B.waitForFunction(()=>document.getElementById('gateStatus').textContent!=='');
  check('duplicate e-mail explained',(await text(B,'gateStatus')).startsWith('Bu e-postayla zaten bir hesap var'),await text(B,'gateStatus'));
  await sign(B,'tavsan@test.local',PASS,true);
  await inApp(B);
  check('partner joined directly as Tavşan',await B.evaluate(()=>role==='partner'&&cloudStatus.together));
  await sync(A);
  await A.waitForFunction(()=>cloudStatus.together&&document.getElementById('inviteBox').hidden);
  check('invite strip disappears for Tilki once joined',true);

  // ---- Tavşan turns notifications on
  await B.click('#togetherTab');
  check('account card explains notifications before they are on',await B.evaluate(()=>!document.getElementById('accountCard').hidden&&document.getElementById('pushToggle').textContent==='Bildirimleri aç'&&!document.getElementById('pushToggle').disabled),await text(B,'pushInfo'));
  await B.evaluate(()=>document.getElementById('profileTab').click());await B.click('#pushToggle');
  await B.waitForFunction(()=>document.getElementById('accountStatus').textContent!=='');
  check('notifications switch on with the server key',(await text(B,'accountStatus'))==='Bildirimler açıldı.'&&await B.evaluate(()=>window.__serverKey===65&&document.getElementById('pushToggle').textContent==='Bildirimleri kapat'),await text(B,'accountStatus'));
  await B.locator('#accountCard').screenshot({path:'/home/claude/test/shots/account-card.png'});
  await B.click('#todayTab');

  // ---- a stranger cannot get in
  const C=await device('C');
  await sign(C,'yabanci@test.local',PASS,true);
  await C.waitForFunction(()=>!document.getElementById('joinBox').hidden);
  await C.fill('#joinCode',code);await C.click('#joinSubmit');
  await C.waitForFunction(()=>document.getElementById('gateStatus').textContent!=='');
  check('used code refused for a third person',(await text(C,'gateStatus'))==='Davet kodu geçersiz ya da kullanılmış.',await text(C,'gateStatus'));
  check('stranger account holds no journal data',await C.evaluate(async()=>{try{await rpc('ia_journal');return false}catch(e){return e.message==='Henüz bir günlüğe bağlı değilsin.'}}));

  // ---- the shared day
  await daily(A,{mood:'mutlu',answer:'Tilkinin cevabı',quiz:[0,1,2,3],note:'Tilkiden not',caption:'Tilkinin karesi',song:'https://youtu.be/tilkiSarki1'});
  await A.waitForFunction(()=>document.querySelector('.finish-hearts')!==null).catch(()=>{});
  for(let i=0;i<40&&pushed.length<4;i++)await new Promise(r=>setTimeout(r,100));
  log('pushes Tavşan received:',JSON.stringify(pushed));
  {const bodies=pushed.map(x=>x.body);check('Tavşan is told about the quiz, the note, the finished page and the song',pushed.length===4&&bodies.includes('Sevgilin bugünün quizini çözdü. Sıra sende 🎯')&&bodies.includes('Sevgilin bugünün şarkısını paylaştı ♪')&&bodies.includes('Sevgilin sana küçük bir not bıraktı ♡')&&bodies.includes('Sevgilin bugünün sayfasını tamamladı. Sıra sende ♡')&&pushed.some(x=>x.title==='Yeni bir not 💌')&&pushed.some(x=>x.title==='Sayfası tamam ✨')&&pushed.every(x=>x.title&&x.title!=='İkimize Ait'),JSON.stringify(bodies))}
  await sync(B);
  const bView=await B.evaluate(()=>({rows:rows.map(r=>[r.mine,r.mood,r.answer,r.hasAnswer,r.choice,r.note,r.hasMood,r.hasNote,r.hasSong]),media:[...media.keys()].sort(),album:document.getElementById('albumCount').textContent}));
  check('B knows A shared mood, note, answer and quiz, but every word is a surprise until B finishes',bView.rows.length===1&&bView.rows[0][1]===''&&bView.rows[0][2]===''&&bView.rows[0][3]===true&&bView.rows[0][4]===''&&bView.rows[0][5]===''&&bView.rows[0][6]===true&&bView.rows[0][7]===true&&bView.rows[0][8]===true,JSON.stringify(bView.rows));
  {
   const shown=page=>page.evaluate(()=>({quote:document.getElementById('quote').textContent,question:document.getElementById('question').textContent,plan:plans[today],rev:bank.rev}));
   const a=await shown(A),b=await shown(B);
   const body=id=>bankFile.items.find(item=>item[0]===id)?.[2];
   check('both see the same dealt quote and question, taken from the server set',!!a.plan&&a.quote===b.quote&&a.question===b.question&&a.question==='“'+body(a.plan[1])+'”'&&a.quote==='“'+body(a.plan[0])+'”'&&JSON.stringify(a.plan)===JSON.stringify(b.plan),JSON.stringify([a,b]));
   const newer=structuredClone(bankFile);newer.rev=2;newer.items.find(item=>item[0]===a.plan[0])[2]='Sunucudan güncellenen söz.';
   await applyBank(newer);
   await A.evaluate(()=>refresh());
   await A.waitForFunction(()=>document.getElementById('quote').textContent==='“Sunucudan güncellenen söz.”',null,{timeout:8000}).catch(()=>{});
   check('a newer set on the server reaches the page by itself',await A.evaluate(()=>document.getElementById('quote').textContent==='“Sunucudan güncellenen söz.”'&&bank.rev===2&&JSON.parse(localStorage.getItem(bankKey)).rev===2));
  }
  check('B does not see A song yet',await B.evaluate(()=>!document.querySelector('#partnerSong a')));
  check('B received A photo and sketch, kept out of the album until B finishes',bView.media.length===2&&bView.album.startsWith('0 kare'),bView.album);
  {
   const where=await (await fetch('http://127.0.0.1:8787/__q',{method:'POST',body:"select count(*) filter (where path is not null) || ' in storage, ' || count(*) filter (where blob is not null) || ' in rows, ' || (select count(*) from storage.objects) || ' files' from public.ia_records where kind='photo' and not deleted"})).json();
   check('pictures taken in the daily flow are kept in file storage',/^[1-9]\d* in storage, 0 in rows, [1-9]\d* files$/.test(where.value),where.value);
  }
  await daily(B,{mood:'huzurlu',answer:'Tavşanın cevabı',quiz:[0,1,3,2],note:'Tavşandan not',caption:'Tavşanın karesi'});
  check('skipping the song still completes the page',await B.evaluate(()=>document.getElementById('progressText').textContent==='6 / 7 görev'&&document.getElementById('finishMessage').textContent.startsWith('Sayfan tamam.')));
  await sync(A);
  await A.click('#responsesTab');
  const cards=await A.evaluate(()=>[...document.querySelectorAll('#responseCards dd')].map(d=>d.textContent));
  check('A reads both answers',cards.includes('Tilkinin cevabı')&&cards.includes('Tavşanın cevabı'),JSON.stringify(cards));
  await A.click('#starPick');
  await A.click('#responseStars button >> nth=1');
  await A.waitForFunction(()=>recordsOf('star').length===1);
  await A.click('#starDone');
  await A.evaluate(()=>{document.getElementById('responseQuizDetails').open=true});
  if(await A.locator('#responsePlans button').count()){await A.click('#responsePlans button >> nth=0');await A.waitForFunction(()=>recordsOf('plan').length===1)}
  await sync(B);
  check('star and plan reach B',await B.evaluate(()=>recordsOf('star').length===1&&recordsOf('plan').length===1));

  // capsule + shared drawing
  await A.click('#togetherTab');
  await A.evaluate(()=>{document.getElementById('capsuleCompose').open=true});
  await A.fill('#capsuleNote','Yarın açınca gülümse.');
  await A.setInputFiles('#capsulePhoto','/home/claude/test/photo.jpg');
  await A.click('#capsuleForm button.action');
  await A.waitForFunction(()=>recordsOf('capsule').length===1);
  await sync(B);
  const sealed=await B.evaluate(()=>{const c=recordsOf('capsule')[0];return {note:c.note,blob:!!c.blob,sealed:c.sealed}});
  check('B holds only a sealed stub',sealed.sealed===true&&sealed.note===undefined&&!sealed.blob,JSON.stringify(sealed));
  await B.click('#togetherTab');
  await B.evaluate(()=>{document.getElementById('sharedSketches').hidden=false}); // the card is off Birlikte; its drawing code still finishes a partner's started drawing
  await B.click('#startRelay');
  await B.waitForSelector('#relayDialog[open]');
  await draw(B,'#relayPaper',[[.2,.2],[.4,.6],[.6,.2]]);
  await B.click('#saveRelay');
  await B.waitForFunction(()=>recordsOf('relay').length===1);
  await sync(A);
  await A.click('#todayTab');
  await A.click('#waitingList .waiting-item:has-text("çizime") button'); // finished from “Seni bekleyenler”
  await A.waitForSelector('#relayDialog[open]');
  await draw(A,'#relayPaper',[[.2,.8],[.8,.8]]);
  await A.click('#saveRelay');
  await A.waitForFunction(()=>recordsOf('relay')[0].added);
  await A.click('#closeRelay').catch(()=>{});
  await sync(B);
  check('finished drawing reaches B',await B.evaluate(()=>!!recordsOf('relay')[0].added));
  for(let i=0;i<30&&pushed.length<6;i++)await new Promise(r=>setTimeout(r,100));
  check('capsule and finished drawing are announced too, once each',pushed.length===6&&pushed[4].tag==='capsule'&&pushed[5].tag==='relayDone',JSON.stringify(pushed.map(p=>p.tag)));

  // ---- Tilki changes the password, Tavşan switches notifications off
  await A.click('#profileTab');
  await A.evaluate(()=>{for(const part of document.querySelectorAll('#accountCard details'))part.open=true});
  await A.fill('#newPassword','yeni-parola-22');
  await A.click('#passwordForm button');
  await A.waitForFunction(()=>document.getElementById('passwordStatus').textContent!=='');
  check('password change confirmed',(await text(A,'passwordStatus'))==='Şifren güncellendi.',await text(A,'passwordStatus'));
  await B.evaluate(()=>document.getElementById('profileTab').click());await B.click('#pushToggle');
  await B.waitForFunction(()=>document.getElementById('accountStatus').textContent==='Bu cihazda bildirimler kapatıldı.');
  check('evening reminder is on by default',await B.evaluate(()=>cloudStatus.remind===true&&document.getElementById('remindToggle').textContent==='Kapat'));
  await B.evaluate(()=>document.getElementById('profileTab').click());await B.click('#remindToggle');
  await B.waitForFunction(()=>document.getElementById('accountStatus').textContent==='Akşam hatırlatması kapatıldı.');
  check('evening reminder can be switched off',await B.evaluate(()=>cloudStatus.remind===false&&document.getElementById('remindToggle').textContent==='Aç'));
  await B.evaluate(()=>document.getElementById('profileTab').click());await B.click('#remindToggle');
  await B.waitForFunction(()=>document.getElementById('accountStatus').textContent==='Akşam hatırlatması açıldı.');
  check('notifications switch off again',await B.evaluate(()=>window.__sub===null&&document.getElementById('pushToggle').textContent==='Bildirimleri aç'));

  await setDay(1);
  await sync(B);await sync(A);
  await B.click('#todayTab');
  check('B gets the capsule alert next day',await B.evaluate(()=>!document.getElementById('capsuleAlert').hidden));
  await B.click('#capsuleAlert');
  await B.waitForSelector('#capsuleDialog[open]');
  await B.click('#capsuleMain');
  await B.waitForFunction(()=>recordsOf('capsule')[0].opened&&!document.getElementById('capsuleLetter').hidden&&document.getElementById('capsuleMain').textContent==='Mektubu aç ✉'&&!document.getElementById('capsuleMain').disabled);
  await B.click('#capsuleMain');
  await B.waitForFunction(()=>!document.getElementById('capsuleLetterPhoto').hidden,null,{timeout:8000}).catch(()=>{});
  check('B reads note and photo after opening, in the window',await B.evaluate(()=>document.getElementById('capsuleLetterText').textContent==='Yarın açınca gülümse.'&&!document.getElementById('capsuleLetterPhoto').hidden&&recordsOf('capsule')[0].blob?.size>500));
  await B.click('#capsuleMain');

  // ---- session upkeep
  const before=await A.evaluate(()=>session.access_token);
  await A.evaluate(()=>{session.expires_at=1;writeSession(session)});
  await sync(A);
  check('expiring session renews itself',await A.evaluate(b=>session.access_token!==b&&readSession().access_token===session.access_token&&ready,before));
  await A.evaluate(()=>{session.access_token='acc-bozuk'});
  await sync(A);
  check('rejected token is replaced and the call retried',await A.evaluate(()=>session.access_token!=='acc-bozuk'&&document.getElementById('error').hidden));

  // ---- sign out wipes the device copy; signing back in restores everything
  const aKinds=await A.evaluate(()=>[...media.values()].map(m=>m.kind).sort().join(','));
  await A.click('#profileTab');await A.click('#profileSignOut');
  await A.waitForFunction(()=>typeof mediaReady!=='undefined'&&mediaReady&&!document.getElementById('gate').hidden&&!cloudMode);
  const wiped=await A.evaluate(async()=>({dbs:(await indexedDB.databases()).map(d=>d.name).filter(n=>n.startsWith('ikimize-ait-ortak')),session:localStorage.getItem('ikimize-ait-oturum')}));
  check('sign-out removes session and cached album from the device',wiped.dbs.length===0&&wiped.session===null,JSON.stringify(wiped));
  await sign(A,'tilki@test.local',PASS,false);
  await A.waitForFunction(()=>document.getElementById('gateStatus').textContent!=='');
  check('old password no longer works',(await text(A,'gateStatus'))==='E-posta ya da şifre hatalı.');
  await sign(A,'tilki@test.local','yeni-parola-22',false);
  await inApp(A);
  await sync(A);
  check('signing in again restores the journal',await A.evaluate(()=>[...media.values()].map(m=>m.kind).sort().join(','))===aKinds&&await A.evaluate(()=>rows.length===2&&role==='self'),aKinds);

  // ---- a phone signs in to the same account
  const D=await device('D',site,{viewport:{width:390,height:780},isMobile:true,hasTouch:true});
  await D.screenshot({path:'/home/claude/test/shots/gate-mobile.png'});
  await sign(D,'tavsan@test.local',PASS,false);
  await inApp(D);await sync(D);
  check('second device of Tavşan gets everything',await D.evaluate(()=>role==='partner'&&rows.length===2&&[...media.values()].filter(m=>m.blob).length===3),await D.evaluate(()=>[...media.values()].map(m=>m.kind).sort().join(',')));
  await D.screenshot({path:'/home/claude/test/shots/cloud-mobile.png'});

  // ---- a dead refresh token sends the device back to the gate, with a reason
  await D.evaluate(()=>{session.expires_at=1;session.refresh_token='ref-gecersiz';writeSession(session)});
  await D.evaluate(()=>{refresh()});
  await D.waitForFunction(()=>typeof cloudMode!=='undefined'&&!cloudMode&&!document.getElementById('gate').hidden&&document.getElementById('gateStatus').textContent!=='',null,{timeout:15000});
  check('expired login returns to the gate with an explanation',(await text(D,'gateStatus'))==='Oturumun kapandı. Tekrar giriş yap.',await text(D,'gateStatus'));

  // ---- the public address is sign-in only: no try-alone mode, none of its notices
  const E=await device('E');
  const shown=id=>E.evaluate(i=>{const e=document.getElementById(i);return !!(e.offsetWidth||e.offsetHeight)},id);
  check('on the web address a visitor only gets sign-in',await E.evaluate(()=>liveSite&&document.querySelector('.shell').classList.contains('gated'))&&await shown('gate')&&!(await shown('tryDemo'))&&!(await shown('demoBanner'))&&!(await shown('testTools'))&&!(await E.evaluate(()=>document.body.innerText.includes('tarayıcıda kalır')||document.body.innerText.includes('Deneme modu'))));
  await E.reload();await E.waitForFunction(()=>mediaReady);
  check('and still does after a reload',await shown('gate')&&!(await shown('demoBanner'))&&!(await shown('tryDemo')));

  const real=errors.filter(e=>!/Failed to load resource/.test(e));
  log('errors',JSON.stringify(real));
  check('no script errors',real.length===0);
  log(failures?('FAILURES: '+failures):'ALL PASSED');
  await setDay(0);
  await sql('truncate public.ia_spaces cascade; truncate auth.users cascade');
  await sql('truncate public.ia_push, public.ia_config, public.ia_notified');
  await sql('truncate public.ia_bank, public.ia_days');
  pushService.close();
  await browser.close();
  process.exit(failures?1:0);
})().catch(async e=>{console.error('TEST CRASH',e);process.exit(1)});
