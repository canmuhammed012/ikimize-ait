// Round 19: ready love notes (one every half hour) and the hourly nudge; every notification says "Sevgilin".
// Runs on what tour.js leaves behind.
const {chromium}=require('playwright');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
const post=(p,t)=>fetch('http://127.0.0.1:8787'+p,{method:'POST',body:t});
const q=async t=>(await (await post('/__q',t)).json()).value;
const uid=email=>`(select id from auth.users where email='${email}')`;
(async()=>{
  await post('/__sql',"delete from public.ia_notified where kind like 'love:%' or kind like 'nudge%'; delete from public.ia_inbox where kind='love'");
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[],sent=[];
  const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true});
  // the notifier asks the database what to send, exactly as the real one does
  await c.route('**/functions/v1/ia-notify',async route=>{
    const kind=JSON.parse(route.request().postData()||'{}').kind;sent.push(kind);
    const plan=JSON.parse(await q(`select public.ia_push_plan(${uid('yaso@test.local')},'${kind}')::text`));
    await route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(plan.send?{sent:1,devices:1}:{sent:0,why:plan.why})});
  });
  const p=await c.newPage();p.on('pageerror',e=>errors.push(e.message));
  await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
  await p.fill('#authEmail','yaso@test.local');await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
  await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
  await p.evaluate(()=>{try{localStorage.removeItem('ikimize-ait-ask');localStorage.removeItem('ikimize-ait-durt')}catch{}renderNudge()});
  await p.waitForTimeout(300);
  // ---------------- the card
  const card=await p.evaluate(()=>({shown:!document.getElementById('loveCard').hidden,chips:[...document.querySelectorAll('#loveChips .love-chip')].map(x=>x.textContent),wait:document.getElementById('loveWait').textContent,tab:!document.getElementById('todayPanel')||document.getElementById('loveCard').closest('[role=tabpanel],section,main')!==null}));
  check('“Bugün” has “Sevgiline anlık mesaj 💌” with ten ready notes',card.shown&&card.chips.length===10&&card.chips[0]==='Seni çok seviyorum ❤️'&&card.chips[1]==='Seni çok özlüyorum 🥺'&&card.wait==='Dokun, hemen gitsin',JSON.stringify(card));
  const box=await p.evaluate(()=>{const r=document.getElementById('loveCard').getBoundingClientRect();return {w:r.width,page:document.documentElement.scrollWidth}});
  check('it fits the phone',box.w<=390&&box.page<=390,JSON.stringify(box));
  // ---------------- one tap sends it
  await p.locator('#loveChips .love-chip').nth(1).click();
  await p.waitForFunction(()=>/^Gönderildi/.test(document.getElementById('loveStatus').textContent),null,{timeout:5000}).catch(()=>{});
  const after=await p.evaluate(()=>({status:document.getElementById('loveStatus').textContent,disabled:[...document.querySelectorAll('#loveChips .love-chip')].every(x=>x.disabled),wait:document.getElementById('loveWait').textContent}));
  check('a tap sends “Seni çok özlüyorum 🥺” right away',sent.includes('love:2')&&/^Gönderildi ♡/.test(after.status),JSON.stringify({sent,after}));
  check('then it rests for half an hour',after.disabled&&/^30 dk sonra yeniden$/.test(after.wait),JSON.stringify(after));
  const inbox=await q(`select body from public.ia_inbox where kind='love' and user_id=${uid('ceren@test.local')} order by created_at desc limit 1`);
  check('the other phone gets “Seni çok özlüyorum 🥺” under the title “Sevgilinden 💌”',inbox==='Seni çok özlüyorum 🥺'&&JSON.parse(await q(`delete from public.ia_notified where kind like 'love:%'; select public.ia_push_plan(${uid('yaso@test.local')},'love:3')::text`)).title==='Sevgilinden 💌',inbox);
  const again=JSON.parse(await q(`select public.ia_push_plan(${uid('yaso@test.local')},'love:1')::text`));
  check('the server holds a second one inside the same half hour too',again.send===false&&again.why==='already-today',JSON.stringify(again));
  check('opening it leads to the card, to answer in one tap',await p.evaluate(()=>inboxRoutes.love.join()==='todayTab,loveCard'));
  await p.evaluate(()=>{localStorage.setItem('ikimize-ait-ask',String(Date.now()-31*60*1000));renderLove()});
  check('half an hour later the notes are ready again',await p.evaluate(()=>[...document.querySelectorAll('#loveChips .love-chip')].every(x=>!x.disabled)&&document.getElementById('loveWait').textContent==='Dokun, hemen gitsin'));
  // ---------------- a note in one's own words
  await p.evaluate(()=>{localStorage.setItem('ikimize-ait-ask',String(Date.now()-31*60*1000));renderLove()});
  await post('/__sql',"delete from public.ia_notified where kind like 'love:%'");
  check('the send button waits for words',await p.evaluate(()=>document.getElementById('loveSend').disabled));
  await p.fill('#loveText','  Akşam   seni almaya geliyorum 🏍️ ');
  await p.click('#loveSend');
  await p.waitForFunction(()=>/^Gönderildi/.test(document.getElementById('loveStatus').textContent),null,{timeout:5000}).catch(()=>{});
  const own=await q(`select body from public.ia_inbox where kind='love' and user_id=${uid('ceren@test.local')} order by created_at desc limit 1`);
  check('one’s own words go out: “Sevgilin: Akşam seni almaya geliyorum 🏍️”',own==='Akşam seni almaya geliyorum 🏍️'&&sent.includes('love:own')&&await p.evaluate(()=>document.getElementById('loveText').value===''),own);
  const stale=JSON.parse(await q(`update public.ia_members set love_at=now()-interval '10 minutes' where user_id=${uid('yaso@test.local')}; delete from public.ia_notified where kind like 'love:%'; select public.ia_push_plan(${uid('yaso@test.local')},'love:own')::text`));
  check('old words are never sent again on their own',stale.send===false&&stale.why==='unknown-kind',JSON.stringify(stale));
  const tooLong=await q(`select public.ia_love_set(repeat('a',121))`).catch(()=>'error');
  check('more than 120 letters is refused',tooLong!=='true',tooLong);
  // ---------------- every notification says "Sevgilin"
  const words=await q(`select string_agg(public.ia_push_plan(${uid('ceren@test.local')},k)->>'body',' | ') from unnest(array['flow','note','capsule','relay','song','nudge','react:photo:😍:2026-12-02']) k`);
  check('all notifications say “Sevgilin”, never “Partnerin”',!/[Pp]artner/.test(words),words);
  // ---------------- the nudge, once an hour
  const nudge=await p.evaluate(()=>!document.getElementById('nudgeCard').hidden);
  if(nudge){
    await p.click('#nudgeBtn');await p.waitForTimeout(500);
    const n=await p.evaluate(()=>({btn:document.getElementById('nudgeBtn').textContent,dis:document.getElementById('nudgeBtn').disabled,text:document.getElementById('nudgeText').textContent}));
    check('after a nudge: “Bir saat sonra yeniden dürtebilirsin.”',n.dis&&n.btn==='Gönderildi ✓'&&n.text==='Dürttün ♡ Bir saat sonra yeniden dürtebilirsin.',JSON.stringify(n));
    await p.evaluate(()=>{localStorage.setItem('ikimize-ait-durt',today+' '+(new Date().getHours()-1));renderNudge()});
    check('an hour later the nudge is ready again',await p.evaluate(()=>!document.getElementById('nudgeBtn').disabled&&document.getElementById('nudgeBtn').textContent==='Dürt ♡'));
  }else check('nudge card shown for this test',false,'partner already finished');
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
