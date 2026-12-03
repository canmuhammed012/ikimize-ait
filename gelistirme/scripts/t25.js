// Round 26: longer texts, twenty reactions plus any emoji, song links that fit in Yanıtlar.
// Runs on what tour.js leaves behind.
const {chromium}=require('playwright');
const finishDay=require('./finishday.js');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
const post=(p,t)=>fetch('http://127.0.0.1:8787'+p,{method:'POST',body:t});
const q=async t=>(await (await post('/__q',t)).json()).value;
(async()=>{
  for(const who of ['ceren@test.local','yaso@test.local'])await finishDay(who);
  await post('/__sql',"update public.ia_entries set song='https://open.spotify.com/track/7abcDEF' where day=public.ia_today()");
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[],pushed=[];
  const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true});
  await c.route('**/functions/v1/ia-notify',route=>{pushed.push(JSON.parse(route.request().postData()||'{}').kind);route.fulfill({status:200,contentType:'application/json',body:'{}'})});
  await c.route('https://open.spotify.com/oembed**',route=>route.fulfill({status:200,contentType:'application/json',headers:{'access-control-allow-origin':'*'},
    body:JSON.stringify({title:'Çok Uzun Bir Şarkı Adı Ki Sütuna Sığmayabilir (Akustik Versiyon) Canlı Kayıt',thumbnail_url:'https://image-cdn-fa.spotifycdn.com/image/abc'})}));
  await c.route('https://itunes.apple.com/search**',route=>route.fulfill({status:200,contentType:'application/json',headers:{'access-control-allow-origin':'*'},body:'{"results":[]}'}));
  await c.route('https://image-cdn-fa.spotifycdn.com/**',route=>route.fulfill({status:200,contentType:'image/jpeg',headers:{'access-control-allow-origin':'*'},body:require('fs').readFileSync('/home/claude/test/photo.jpg')}));
  const p=await c.newPage();p.on('pageerror',e=>errors.push(e.message));
  await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
  await p.fill('#authEmail','ceren@test.local');await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
  await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
  await p.evaluate(()=>{for(const d of document.querySelectorAll('dialog[open]'))d.close()});
  // ---------------- longer texts
  const limits=await p.evaluate(()=>['answer','note','capsuleNote','albumCaption','loveText'].map(id=>document.getElementById(id).maxLength));
  check('room to write: answer 1200, note 600, letter 1500, caption 160, love note 240',limits.join()==='1200,600,1500,160,240',limits.join());
  const long=await p.evaluate(async()=>{try{await save('note','♡'.repeat(10)+' '+'uzun bir not '.repeat(40));return 'ok'}catch(e){return e.message}});
  check('the server takes a 500-letter note',long==='ok',long);
  // ---------------- reactions
  await p.evaluate(()=>{const b=reactControl(today,otherRole(),'note','Not');b.id='testReact';document.querySelector('main').prepend(b);b.scrollIntoView()});
  await p.click('#testReact');
  const pick=await p.evaluate(()=>({n:document.querySelectorAll('#reactPicker .react-choice').length,all:[...document.querySelectorAll('#reactPicker .react-choice')].map(x=>x.textContent).join(''),w:document.getElementById('reactPicker').getBoundingClientRect().width}));
  check('twenty reactions — 🐰 🦊 🐱 among them — and “+”',pick.n===21&&/🐰/.test(pick.all)&&/🦊/.test(pick.all)&&/🐱/.test(pick.all)&&pick.all.endsWith('+')&&pick.w<=380,JSON.stringify(pick));
  await p.click('#reactPicker .react-choice:has-text("🦊")');await p.waitForTimeout(600);
  const fox=await q("select data->>'emoji' from public.ia_records where kind='react' order by updated_at desc limit 1");
  check('🦊 is saved and the other one is told',fox==='🦊'&&pushed.some(k=>/^react:note:🦊:/.test(k)),JSON.stringify([fox,pushed]));
  await p.evaluate(()=>{const old=document.getElementById('testReact');const b=reactControl(today,otherRole(),'note','Not');b.id='testReact';old.replaceWith(b)});
  await p.click('#testReact');await p.click('#reactPicker .react-more');
  await p.fill('#reactPicker .react-field','abc');
  check('plain letters are not an emoji',await p.evaluate(()=>document.querySelector('#reactPicker .react-send').disabled));
  await p.fill('#reactPicker .react-field','🐻‍❄️');
  await p.click('#reactPicker .react-send');await p.waitForTimeout(700);
  const bear=await q("select data->>'emoji' from public.ia_records where kind='react' order by updated_at desc limit 1");
  check('“+” takes any emoji from the keyboard (🐻‍❄️)',bear==='🐻‍❄️'&&pushed.some(k=>k.startsWith('react:note:🐻‍❄️:')),JSON.stringify([bear,pushed.slice(-1)]));
  const plan=JSON.parse(await q("delete from public.ia_notified where kind like 'react:%'; select public.ia_push_plan((select id from auth.users where email='ceren@test.local'),'react:note:🐻‍❄️:'||public.ia_today())::text"));
  check('…and the notification says so',plan.body==='Sevgilin notuna 🐻‍❄️ bıraktı',JSON.stringify(plan));
  const bad=await q("select public.ia_push_plan((select id from auth.users where email='ceren@test.local'),'react:note:hello:'||public.ia_today())->>'why'");
  check('words instead of an emoji are refused by the server',bad==='unknown-kind',bad);
  // ---------------- song links fit in Yanıtlar
  await p.evaluate(()=>{tab(tabs.indexOf(document.getElementById('responsesTab')));document.getElementById('responseDay').value=today;renderResponses()});
  await p.waitForTimeout(1500);
  const fit=await p.evaluate(()=>[...document.querySelectorAll('#responseSharing .song-rich')].map(a=>{const dd=a.parentElement.getBoundingClientRect(),r=a.getBoundingClientRect();return {in:r.right<=dd.right+1&&r.left>=dd.left-1,page:document.documentElement.scrollWidth,title:a.querySelector('.song-title').textContent}}));
  check('song links fit their column in Yanıtlar',fit.length===2&&fit.every(x=>x.in&&x.page<=390),JSON.stringify(fit));
  await p.evaluate(()=>document.querySelector('#responseSharing .song-rich').scrollIntoView({block:'center'}));await p.screenshot({path:'/tmp/songs-yanit.png'});
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
