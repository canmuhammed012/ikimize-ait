// Round 15: badges and charms, the nudge, the week, the streak shield, the frequency.
// Runs on what tour.js leaves behind.
const {chromium}=require('playwright');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
const post=(p,t)=>fetch('http://127.0.0.1:8787'+p,{method:'POST',body:t});
const q=async t=>(await (await post('/__q',t)).json()).value;
(async()=>{
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[],notified=[];
  async function phone(email,human){
    const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true});
    if(human)await c.addInitScript(()=>{Object.defineProperty(Navigator.prototype,'webdriver',{get:()=>false});localStorage.setItem('ikimize-ait-karsilama','2999-01-01'.slice(0,0)+new Date().toISOString().slice(0,10))});
    await c.route('**/functions/v1/ia-notify',async route=>{notified.push(email+' '+JSON.parse(route.request().postData()||'{}').kind);await route.fulfill({status:200,contentType:'application/json',body:'{"send":false}'})});
    const p=await c.newPage();p.on('pageerror',e=>errors.push(email+' '+e.message));
    await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
    await p.fill('#authEmail',email);await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
    await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
    if(human){await p.waitForFunction(()=>document.getElementById('capsuleDialog').open,null,{timeout:4000}).then(()=>p.click('#capsuleMain')).catch(()=>{});}
    await p.waitForTimeout(1200);return p;
  }
  // ---------------- the collection opens with a summary, then each new one gets its moment
  const C=await phone('ceren@test.local',true);
  await C.evaluate(()=>{if(document.getElementById('dayWelcome').open)document.getElementById('dayWelcome').close();checkBadges()});
  await C.waitForFunction(()=>document.getElementById('badgeDialog').open,null,{timeout:8000}).catch(()=>{});
  const first=await C.evaluate(()=>({open:document.getElementById('badgeDialog').open,kind:document.getElementById('badgeKind').textContent,title:document.getElementById('badgeTitle').textContent}));
  check('the first time: “Koleksiyonunuz hazır”, with what you already earned',first.open&&first.kind==='Koleksiyonunuz hazır'&&/^Şimdiden \d+ rozet, \d+ charm!$/.test(first.title),JSON.stringify(first));
  await C.click('#badgeOk');await C.waitForTimeout(500);
  await C.evaluate(()=>checkBadges());await C.waitForTimeout(300);
  check('and it does not repeat',await C.evaluate(()=>!document.getElementById('badgeDialog').open));
  // a first ❤️ given unlocks the “Gül” charm
  const had=await C.evaluate(()=>recordsOf('react').some(r=>r.person===role&&r.emoji==='❤️'));
  if(!had){
    await C.evaluate(async()=>{const day=today;await changeExtras([{id:reactId(day,otherRole(),'answer'),kind:'react',day,person:role,owner:otherRole(),type:'answer',emoji:'❤️'}])});
    await C.evaluate(()=>checkBadges());
    await C.waitForFunction(()=>document.getElementById('badgeDialog').open,null,{timeout:8000}).catch(()=>{});
    const gul=await C.evaluate(()=>({kind:document.getElementById('badgeKind').textContent,title:document.getElementById('badgeTitle').textContent,big:document.getElementById('badgeBig').textContent,bits:document.querySelectorAll('.confetti-bit').length}));
    check('a new one is celebrated: “Yeni charm’ın · Gül 🌹”',gul.kind==='Yeni charm’ın'&&gul.title==='Gül'&&gul.big==='🌹'&&gul.bits>0,JSON.stringify(gul));
    await C.click('#badgeSee');await C.waitForTimeout(700);
    check('“Koleksiyonu gör” opens the wall',await C.evaluate(()=>!document.getElementById('skyPane').hidden&&!document.getElementById('badgeDialog').open&&document.getElementById('badgeWall').getBoundingClientRect().top<innerHeight));
  }else check('(the heart was given before)',true);
  // ---------------- the wall
  await C.click('#skyTab');await C.waitForTimeout(600);
  const wall=await C.evaluate(()=>({sum:document.getElementById('badgeSummary').textContent,charms:document.querySelectorAll('#charmBracelet .charm').length,badges:document.querySelectorAll('#badgeGrid .badge-tile').length,on:document.querySelectorAll('#badgeGrid .badge-tile.on').length,lockedBar:!!document.querySelector('#badgeGrid .badge-tile:not(.on) .badge-bar i')}));
  check('the wall counts badges and charms, shows the shared ones first',/^\d+ \/ 43 rozet · \d+ \/ 28 charm$/.test(wall.sum)&&wall.charms===10&&wall.badges===19&&wall.lockedBar,JSON.stringify(wall));
  await C.click('.badge-tabs [data-scope="mine"]');await C.waitForTimeout(400);
  const mine=await C.evaluate(()=>({charms:[...document.querySelectorAll('#charmBracelet .charm.on')].map(c=>c.textContent),badges:document.querySelectorAll('#badgeGrid .badge-tile').length,pressed:document.querySelector('.badge-tabs [data-scope="mine"]').getAttribute('aria-pressed')}));
  check('“Benim” shows your own: the rose is on the bracelet',mine.pressed==='true'&&mine.badges===12&&mine.charms.includes('🌹'),JSON.stringify(mine));
  await C.click('#charmBracelet .charm.on');
  check('tapping a charm tells its story',await C.evaluate(()=>/·/.test(document.getElementById('charmInfo').textContent)&&!document.getElementById('charmInfo').textContent.startsWith('Bir charm')));
  await C.click('.badge-tabs [data-scope="theirs"]');await C.waitForTimeout(300);
  check('“Partnerimin” shows the partner’s',await C.evaluate(()=>document.querySelectorAll('#badgeGrid .badge-tile').length===12&&document.querySelector('.badge-tabs [data-scope="theirs"]').getAttribute('aria-pressed')==='true'));
  // ---------------- frequency and the week
  const freq=await C.evaluate(()=>({text:document.getElementById('frequencyBody').textContent,bars:document.querySelectorAll('#frequencyBody .frequency-col').length,quizzes:quizDays().length}));
  check('the frequency card: a % for the month and six months of bars (or how it starts)',freq.quizzes?freq.bars===6&&/%\d+|—/.test(freq.text):/frekansınız ölçülmeye başlar/.test(freq.text),JSON.stringify(freq));
  const week=await C.evaluate(()=>({title:document.getElementById('weekCardTitle')?.textContent,stats:document.querySelectorAll('#weekCard .week-stat').length,hearts:document.querySelector('#weekCard .week-stat b')?.textContent}));
  check('the week card: hearts, days together, stars, best quiz',week.title==='Bu hafta'&&week.stats===4&&/^♥ \d+$/.test(week.hearts),JSON.stringify(week));
  await C.click('#weekCard .week-nav button:first-child');await C.waitForTimeout(200);
  check('and you can step back a week',await C.evaluate(()=>document.getElementById('weekCardTitle').textContent==='Geçen hafta'&&!document.querySelector('#weekCard .week-nav button:last-child').disabled));
  // ---------------- the shield
  const shield=await C.evaluate(()=>{
    const keep=[rows,new Map(media)];
    const days=[prior(today),prior(prior(today)),prior(prior(prior(prior(today))))];
    const full=(day,mine)=>({day,mine,mood:'mutlu',note:'♡',answer:mine?'evet':'',hasAnswer:true,hasQuiz:true,choice:mine?'0123':''});
    rows=[...rows.filter(r=>r.day!==today&&!days.includes(r.day)&&r.day!==prior(prior(prior(today)))),...days.flatMap(d=>[full(d,true),full(d,false)])];
    for(const d of days)for(const p of ['self','partner'])for(const k of ['photo','sketch'])media.set(mediaKey(k,d,p),{id:mediaKey(k,d,p),kind:k,day:d,person:p});
    const info=streakInfo();renderStreak();
    const out={current:info.current,saved:info.saved,line:document.getElementById('shieldLine').textContent};
    rows=keep[0];media.clear();for(const [k,v] of keep[1])media.set(k,v);renderStreak();
    return out;
  });
  check('a single missed day does not break the streak, and the card says which day was saved',shield.current===3&&shield.saved.length===1&&shield.line.startsWith('🛡 Seri koruyucu ')&&shield.line.includes('kurtardı'),JSON.stringify(shield));
  check('and only one such day a month',await C.evaluate(()=>{
    const keep=[rows,new Map(media)];
    const d=n=>{let x=today;for(let i=0;i<n;i++)x=prior(x);return x};
    const done=[1,3,5].map(d);
    const full=(day,mine)=>({day,mine,mood:'mutlu',note:'♡',answer:'evet',hasAnswer:true,hasQuiz:true,choice:'0123'});
    rows=done.flatMap(x=>[full(x,true),full(x,false)]);
    for(const x of done)for(const p of ['self','partner'])for(const k of ['photo','sketch'])media.set(mediaKey(k,x,p),{id:mediaKey(k,x,p)});
    const info=streakInfo();
    rows=keep[0];media.clear();for(const [k,v] of keep[1])media.set(k,v);
    return info.current===(d(2).slice(0,7)===d(4).slice(0,7)?2:3);
  }));
  // ---------------- the sky: a day you both finished shines
  const sky=await C.evaluate(()=>{
    const keep=[rows,new Map(media)];const d=prior(today);
    const full=(day,mine)=>({day,mine,mood:'mutlu',note:'♡',answer:'evet',hasAnswer:true,hasQuiz:true,choice:'0123'});
    rows=[...rows.filter(r=>r.day!==d),full(d,true),full(d,false)];
    for(const p of ['self','partner'])for(const k of ['photo','sketch'])media.set(mediaKey(k,d,p),{id:mediaKey(k,d,p)});
    renderSky(jointDays());
    const out={full:document.querySelectorAll('#stars .star.full').length,glow:document.querySelectorAll('#stars .star-glow').length,count:document.getElementById('skyCount').textContent};
    rows=keep[0];media.clear();for(const [k,v] of keep[1])media.set(k,v);renderSky(jointDays());
    return out;
  });
  check('in the sky a day you both finished shines, unlike the others',sky.full>=1&&sky.glow===sky.full&&/parlayan 🌟/.test(sky.count),JSON.stringify(sky));
  check('Birlikte no longer has the “Çizimi tamamla” card',await C.evaluate(()=>document.getElementById('sharedSketches').hidden));
  // ---------------- the nudge
  await C.click('#todayTab');await C.waitForTimeout(400);
  const Y=await phone('yaso@test.local',false);
  const n1=await Y.evaluate(()=>({shown:!document.getElementById('nudgeCard').hidden,title:document.getElementById('nudgeTitle').textContent,button:document.getElementById('nudgeBtn').textContent,steps:partnerSteps()}));
  check('when the partner has not finished: a nudge card with “Dürt ♡”',n1.shown&&n1.button==='Dürt ♡'&&(n1.steps?n1.title==='Partnerin bugün '+n1.steps+' / 7 adımda':n1.title==='Partnerin bugün henüz başlamadı'),JSON.stringify(n1));
  await Y.click('#nudgeBtn');await Y.waitForTimeout(500);
  check('one tap sends it, once a day',notified.includes('yaso@test.local nudge')&&await Y.evaluate(()=>document.getElementById('nudgeBtn').disabled&&document.getElementById('nudgeBtn').textContent==='Gönderildi ✓'&&document.getElementById('nudgeText').textContent.startsWith('Dürttün')));
  const body=JSON.parse(await q("select public.ia_push_plan((select m.user_id from public.ia_members m join auth.users u on u.id=m.user_id where u.email='yaso@test.local'),'nudge')::text"));
  check('the partner reads “Partnerin seni bekliyor ♡ …”, and it opens today’s steps',(body.body==='Partnerin seni bekliyor ♡ Bugünün sayfasını birlikte dolduralım.'||body.why==='already-today')&&await Y.evaluate(()=>inboxRoutes.nudge[1]==='dailyFlow'),JSON.stringify(body));
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
