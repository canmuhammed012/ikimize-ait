// Round 11: emoji reactions (and their notification), the app-icon badge, the starred
// memories timeline, "a year ago today" and the streak. Runs on what tour.js leaves behind.
const {chromium}=require('playwright');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
const post=(p,t)=>fetch('http://127.0.0.1:8787'+p,{method:'POST',body:t});
const q=async t=>(await (await post('/__q',t)).json()).value;
(async()=>{
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[],notified=[];
  async function phone(email){
    const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true});
    await c.addInitScript(()=>{window.__badges=[];navigator.setAppBadge=n=>{__badges.push(n);return Promise.resolve()};navigator.clearAppBadge=()=>{__badges.push(0);return Promise.resolve()}});
    await c.route('**/functions/v1/ia-notify',async route=>{notified.push(email+' '+JSON.parse(route.request().postData()||'{}').kind);await route.fulfill({status:200,contentType:'application/json',body:'{"sent":0}'})});
    const p=await c.newPage();p.on('pageerror',e=>errors.push(email+' '+e.message));
    await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
    await p.fill('#authEmail',email);await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
    await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
    await p.waitForTimeout(800);return p;
  }
  const sync=p=>p.evaluate(async()=>{await refresh(false,true);await new Promise(r=>setTimeout(r,80));while(pulling)await new Promise(r=>setTimeout(r,30));cloudPull();await new Promise(r=>setTimeout(r,120));while(pulling)await new Promise(r=>setTimeout(r,30))});
  await require('./finishday.js')('ceren@test.local'); // Ceren's own page is done, so Yaso's day is open to her
  const Y=await phone('yaso@test.local'),C=await phone('ceren@test.local');
  // ---------------- Yaso leaves a note; Ceren reacts to it right from "Seni bekleyenler"
  await Y.evaluate(()=>save('note','Bugün seni çok düşündüm'));await Y.waitForFunction(()=>!saving);
  await sync(C);await C.evaluate(()=>scrollTo(0,0));await C.waitForTimeout(600);
  const noteItem=C.locator('#waitingList .waiting-item:has-text("notu")');
  check('the partner’s note is waiting, with a reaction button beside it',await noteItem.count()===1&&await noteItem.locator('.react-button').count()===1);
  await noteItem.locator('.react-button').click();
  check('tapping it opens twenty emojis and “+”',await C.evaluate(()=>{const p=document.getElementById('reactPicker');return !p.hidden&&p.querySelectorAll('.react-choice').length===21&&p.getBoundingClientRect().top>0&&p.getBoundingClientRect().right<=innerWidth}));
  await C.click('#reactPicker .react-choice:has-text("😂")');
  await C.waitForFunction(()=>reactionFor(today,otherRole(),'note')==='😂',null,{timeout:8000}).catch(()=>{});
  check('one tap leaves it, and the button now shows 😂',await C.evaluate(()=>document.getElementById('reactPicker').hidden&&reactionFor(today,otherRole(),'note')==='😂'&&document.querySelector('#waitingList .waiting-item .react-button.on')?.textContent==='😂'));
  check('it is saved on the server as a reaction',await q("select count(*)::int from public.ia_records where kind='react' and not deleted and data->>'emoji'='😂'")===1);
  const today=await C.evaluate(()=>today);
  check('and the partner is told: react:note:😂:'+today,notified.includes('ceren@test.local react:note:😂:'+today),JSON.stringify(notified));
  check('the notification reads “Sevgilin notuna 😂 bıraktı”',await q("select public.ia_push_plan((select m.user_id from public.ia_members m join auth.users u on u.id=m.user_id where u.email='ceren@test.local'),'react:note:😂:"+today+"')::text").then(t=>{const j=JSON.parse(t);return j.body==='Sevgilin notuna 😂 bıraktı'&&(j.tag==='react'||j.why==='no-device')}));
  check('and it lands in the bell, leading to the waiting list',await q("select count(*)::int from public.ia_inbox where kind='react' and body='Sevgilin notuna 😂 bıraktı'")>=1&&await C.evaluate(()=>inboxRoutes.react[0]==='todayTab'));
  const bad=await C.evaluate(async()=>{const out=[];
    for(const r of [{emoji:'abc'},{person:otherRole()},{owner:role},{type:'mood'}]){
      const base={id:reactId(today,otherRole(),'note'),kind:'react',day:today,person:role,owner:otherRole(),type:'note',emoji:'❤️',...r};
      if(r.owner)base.id=reactId(today,role,'note');if(r.type)base.id=reactId(today,otherRole(),'mood');
      try{await cloudPut(base);out.push('saved')}catch(e){out.push(e.message)}}
    return out});
  check('the server refuses made-up emojis and forged reactions',bad.every(m=>m==='Geçersiz tepki.'),JSON.stringify(bad));
  // ---------------- Yaso sees it: on the first screen, on his card, on the app icon
  await sync(Y);await Y.waitForTimeout(500);
  const yWait=await Y.evaluate(()=>({items:[...document.querySelectorAll('#waitingList .waiting-item strong')].map(x=>x.textContent),count:document.getElementById('waitingCount').textContent,badge:__badges.at(-1)}));
  check('Yaso’s “Seni bekleyenler” says “Sevgilin notuna 😂 bıraktı”',yWait.items[0]==='Sevgilin notuna 😂 bıraktı',JSON.stringify(yWait));
  check('the app icon shows the same number as the list',String(yWait.badge)===yWait.count&&yWait.badge>0,JSON.stringify(yWait));
  await Y.click('#waitingList .waiting-item:has-text("😂") button');await Y.waitForTimeout(900);
  check('“Gör” opens that day, with 😂 under his note',await Y.evaluate(()=>!document.getElementById('responsesPane').hidden&&document.getElementById('responseDay').value===today&&document.querySelector('#responseTopic-note .response-value .react-badge')?.textContent==='😂'));
  await Y.click('#todayTab');await Y.waitForTimeout(600);
  check('once seen it leaves the list, and the icon number drops',await Y.evaluate(()=>![...document.querySelectorAll('#waitingList .waiting-item strong')].some(x=>x.textContent.includes('😂'))&&String(__badges.at(-1))===(document.getElementById('waitingCount').textContent||'0')));
  // ---------------- reacting from the answer cards and the album; the same emoji again takes it back
  await C.click('#responsesTab');await C.waitForTimeout(900);
  const cardButton=C.locator('#responseSharing #responseTopic-note .response-value').nth(1).locator('.react-button');
  check('on Yanıtlar the partner’s note carries the reaction too',await cardButton.count()>=1&&(await cardButton.last().textContent())==='😂');
  await cardButton.last().click();await C.click('#reactPicker .react-choice.on');
  await C.waitForFunction(()=>!reactionFor(today,otherRole(),'note'),null,{timeout:8000}).catch(()=>{});
  check('choosing the same emoji again removes it',await C.evaluate(()=>!reactionFor(today,otherRole(),'note'))&&await q("select count(*)::int from public.ia_records where kind='react' and not deleted and data->>'type'='note'")===0);
  await C.click('#todayTab');await C.waitForTimeout(500);
  await C.click('#skyTab');await C.waitForTimeout(600);
  const albumButton=C.locator('#collage .polaroid .react-button.on-photo').first();
  check('the partner’s photos in the album can be reacted to; your own cannot',await C.evaluate(()=>{const cards=[...document.querySelectorAll('#collage .polaroid')];return cards.length>0&&cards.every(card=>!!card.querySelector('.react-button')===!card.querySelector('.photo-open').dataset.photoId.includes('/'+role+'/'))}));
  await albumButton.scrollIntoViewIfNeeded();await albumButton.click();await C.click('#reactPicker .react-choice:has-text("❤️")');
  await C.waitForFunction(()=>recordsOf('react').some(r=>r.type==='photo'&&r.emoji==='❤️'),null,{timeout:8000}).catch(()=>{});
  check('a heart on a photo, from the album',await C.evaluate(()=>recordsOf('react').some(r=>r.type==='photo'&&r.emoji==='❤️')&&!!document.querySelector('#collage .react-button.on-photo.on')));
  await C.locator('#collage .react-button.on-photo').first().click();
  await C.keyboard.press('Escape');
  check('Escape closes the emojis and gives the focus back',await C.evaluate(()=>document.getElementById('reactPicker').hidden&&document.activeElement.classList.contains('react-button')));
  await sync(Y);
  check('Yaso’s own photo shows the heart she left',await Y.evaluate(()=>[...document.querySelectorAll('#collage .react-badge.on-photo')].some(x=>x.textContent==='❤️')));
  // ---------------- starred memories timeline
  const star=C.locator('#collage .polaroid .star-toggle:not(.on)').first();
  await star.scrollIntoViewIfNeeded();await star.click();
  await C.waitForTimeout(800);
  await C.evaluate(()=>scrollTo(0,0));await C.waitForTimeout(500);
  const tl=await C.evaluate(()=>({items:document.querySelectorAll('#favoriteList .memory-item').length,stars:recordsOf('star').length,months:document.querySelectorAll('#favoriteList .memory-month').length,thumbs:document.querySelectorAll('#favoriteList .memory-thumb').length,total:document.getElementById('memoryTotal').textContent}));
  check('starred memories line up on a timeline with month headings and pictures',tl.items>=1&&tl.months>=1&&tl.thumbs>=1&&tl.total===String(tl.items),JSON.stringify(tl));
  await C.click('#favoriteList .memory-item');await C.waitForTimeout(700);
  check('a memory opens: a picture in the viewer, an answer on its day',await C.evaluate(()=>document.getElementById('photoViewer').open||!document.getElementById('responsesPane').hidden));
  await C.evaluate(()=>{if(document.getElementById('photoViewer').open)document.getElementById('photoViewer').close()});
  // ---------------- a year ago today
  const space=await q("select space_id::text from public.ia_members m join auth.users u on u.id=m.user_id where u.email='ceren@test.local'");
  const yearAgo=String(+today.slice(0,4)-1)+today.slice(4);
  await post('/__sql',`insert into public.ia_entries(space_id,day,person,mood,answer,note) values ('${space}','${yearAgo}','self','mutlu','Seninle ilk kahvemiz.','♡'),('${space}','${yearAgo}','partner','huzurlu','O gün çok güldük.','') on conflict do nothing`);
  await sync(C);await C.click('#todayTab');await C.waitForTimeout(900);
  const memory=await C.evaluate(()=>{const box=document.getElementById('onThisDay');return {shown:!box.hidden,title:box.querySelector('h2')?.textContent,said:box.querySelector('.memory-said')?.textContent,after:box.previousElementSibling?.id}});
  check('“Bir yıl önce bugün” shows on the first screen, with what you wrote',memory.shown&&memory.title==='Bir yıl önce bugün'&&/O gün çok güldük|Seninle ilk kahvemiz/.test(memory.said||''),JSON.stringify(memory));
  await C.click('#onThisDay .memory-go');await C.waitForTimeout(700);
  check('“O güne dön” opens that day a year ago',await C.evaluate(y=>document.getElementById('responseDay').value===y,yearAgo));
  await C.click('#todayTab');await C.waitForTimeout(400);await C.click('#onThisDay .memory-close');
  check('and it can be put away for today',await C.evaluate(()=>document.getElementById('onThisDay').hidden));
  // ---------------- the streak
  const streak=await C.evaluate(()=>{
    const keep=[rows,new Map(media)];
    const days=[prior(today),prior(prior(today)),prior(prior(prior(today))),prior(prior(prior(prior(prior(today)))))];
    const full=(day,mine)=>({day,mine,mood:'mutlu',note:'♡',answer:mine?'evet':'',hasAnswer:true,hasQuiz:true,choice:mine?'0123':''});
    rows=[...rows.filter(r=>!days.includes(r.day)&&r.day!==today),...days.flatMap(d=>[full(d,true),full(d,false)])];
    for(const d of days)for(const p of ['self','partner'])for(const k of ['photo','sketch'])media.set(mediaKey(k,d,p),{id:mediaKey(k,d,p),kind:k,day:d,person:p});
    renderStreak();
    const before={chip:document.getElementById('streakChip').textContent,title:document.getElementById('streakTitle').textContent,line:document.getElementById('streakLine').textContent};
    rows.push(full(today,true),full(today,false));
    for(const p of ['self','partner'])for(const k of ['photo','sketch'])media.set(mediaKey(k,today,p),{id:mediaKey(k,today,p),kind:k,day:today,person:p});
    renderStreak();
    const after={chip:document.getElementById('streakChip').textContent,title:document.getElementById('streakTitle').textContent};
    rows=keep[0];media.clear();for(const [k,v] of keep[1])media.set(k,v);renderStreak();
    return {before,after};
  });
  check('three days, a missed day the shield bridges, one more: “🔥 4 gün · bugün de bitirin”',streak.before.chip==='🔥 4 gün · bugün de bitirin'&&streak.before.line.includes('En uzun seriniz: 4 gün'),JSON.stringify(streak));
  check('when both finish today it becomes 5: “5 gündür ikiniz de buradasınız”',streak.after.chip==='🔥 5 günlük seri'&&streak.after.title==='5 gündür ikiniz de buradasınız',JSON.stringify(streak));
  await C.click('#streakChip');await C.waitForTimeout(900);
  check('the chip leads to the streak on Gökyüzü',await C.evaluate(()=>!document.getElementById('skyPane').hidden&&Math.abs(document.getElementById('streakCard').getBoundingClientRect().top)<innerHeight));
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
