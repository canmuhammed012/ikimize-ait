// Round 14: the day as a game — welcome window, the journey one step at a time, cheers,
// the celebration. Runs on what tour.js leaves behind (Ceren has not started today).
const {chromium}=require('playwright');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
(async()=>{
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[];
  const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true});
  await c.addInitScript(()=>{Object.defineProperty(Navigator.prototype,'webdriver',{get:()=>false})});
  await c.route('**/functions/v1/ia-notify',route=>route.fulfill({status:200,contentType:'application/json',body:'{}'}));
  const p=await c.newPage();p.on('pageerror',e=>errors.push(e.message));
  await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
  await p.fill('#authEmail','ceren@test.local');await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
  await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
  // an envelope sealed for later is announced first; this test is about the welcome
  await p.waitForFunction(()=>document.getElementById('capsuleDialog').open,null,{timeout:4000}).then(()=>p.click('#capsuleMain')).catch(()=>{});
  await p.waitForFunction(()=>document.getElementById('dayWelcome').open,null,{timeout:8000}).catch(()=>{});
  await p.waitForTimeout(900);
  const w=await p.evaluate(()=>({open:document.getElementById('dayWelcome').open,title:document.getElementById('welcomeTitle').textContent,quote:document.getElementById('welcomeQuote').textContent,same:document.getElementById('welcomeQuote').textContent==='“'+quoteFor(today)+'”',
    steps:document.querySelectorAll('#welcomeSteps li').length,plan:document.getElementById('welcomePlan').textContent,partner:document.getElementById('welcomePartner').textContent,start:document.getElementById('welcomeStart').textContent,focus:document.activeElement.id}));
  check('the first open of the day greets with the word of the day',w.open&&/^(Günaydın|İyi günler|İyi akşamlar|İyi geceler), Ceren ♡$/.test(w.title)&&w.same,JSON.stringify(w));
  check('it shows the seven steps, the time it takes and where the partner is',w.steps===7&&w.plan==='Bugün 7 küçük adım var · yaklaşık 5 dakika.'&&/Partnerin bugün \d adımı bitirdi\./.test(w.partner),JSON.stringify(w));
  check('“Başlayalım ♡” is ready under the thumb, “Daha sonra” beside it',w.start==='Başlayalım ♡'&&w.focus==='welcomeStart'&&await p.isVisible('#welcomeLater'));
  await p.click('#welcomeLater');
  await p.waitForTimeout(300);await p.evaluate(()=>{badgeQueue=[];if(document.getElementById('badgeDialog').open)document.getElementById('badgeDialog').close()});
  check('“Daha sonra” closes it, the day waits on the page',await p.evaluate(()=>!document.getElementById('dayWelcome').open&&!document.body.classList.contains('journey')));
  await p.reload();await p.waitForFunction(()=>ready&&cloudStatus?.member&&mediaReady,null,{timeout:15000});await p.waitForTimeout(1500);
  check('it comes once a day, not on every open',await p.evaluate(()=>!document.getElementById('dayWelcome').open));
  // ---------------- the journey
  for(let i=0;i<3;i++){if(await p.evaluate(()=>document.getElementById('capsuleDialog').open)){await p.click('#capsuleMain');await p.waitForTimeout(500)}}
  await p.evaluate(()=>{badgeQueue=[];if(document.getElementById('badgeDialog').open)document.getElementById('badgeDialog').close()});
  await p.click('#heroCta');await p.waitForTimeout(700);
  const j=await p.evaluate(()=>({on:document.body.classList.contains('journey'),bar:!document.getElementById('journeyBar').hidden,hero:getComputedStyle(document.querySelector('.hero')).display,nav:getComputedStyle(document.querySelector('.top')).display,
    step:document.getElementById('journeyStep').textContent,segs:document.querySelectorAll('#journeyTrack .journey-seg').length,hearts:document.getElementById('journeyHearts').textContent,visible:!document.querySelector('[data-task="mood"]').hidden}));
  check('the hero button starts the journey: only the step on screen',j.on&&j.bar&&j.hero==='none'&&j.nav==='none'&&j.visible,JSON.stringify(j));
  check('a bar on top: seven segments, “Adım 1 / 7 · Ruh hali”, hearts',j.segs===7&&j.step==='Adım 1 / 7 · Ruh hali'&&j.hearts==='♥ 0',JSON.stringify(j));
  await p.click('[data-mood="mutlu"]');
  await p.waitForFunction(()=>completedTasks()[0]&&!saving);await p.waitForTimeout(300);
  const c1=await p.evaluate(()=>({toast:document.getElementById('journeyStep').classList.contains('cheer')?document.getElementById('journeyStep').textContent:'',hearts:document.getElementById('journeyHearts').textContent,seg:document.querySelector('#journeyTrack .journey-seg').classList.contains('done'),bits:document.querySelectorAll('.confetti-bit').length}));
  check('every step done gets a cheer in the bar (nothing covers the step), a heart and a little confetti',c1.toast==='Ruh halin kaydedildi, partnerin görecek ♡'&&c1.hearts==='♥ 1'&&c1.seg&&c1.bits>0,JSON.stringify(c1));
  await p.click('#journeyClose');await p.waitForTimeout(400);
  check('✕ takes a break: the page comes back, the button says where to continue',await p.evaluate(()=>!document.getElementById('journeyToast').hidden&&document.getElementById('journeyToast').textContent.startsWith('Ara verdik')&&!document.body.classList.contains('journey')&&getComputedStyle(document.querySelector('.hero')).display!=='none'&&document.getElementById('heroCta').textContent.startsWith('Devam et')));
  await p.click('#heroCta');await p.waitForTimeout(500);
  check('and continuing picks up at the next step',await p.evaluate(()=>document.body.classList.contains('journey')&&flowTasks[flowIndex][0]==='answer'&&document.getElementById('journeyStep').textContent==='Adım 2 / 7 · Soru'));
  await p.fill('#answer','Seninle çay ve kurabiye.');await p.click('#flowNext');
  await p.waitForFunction(()=>flowTasks[flowIndex][0]==='quiz'&&!flowMoving&&!saving);
  for(const option of [0,1,2,3]){await p.click('#quizOptions [data-option="'+option+'"]');await p.click('#flowNext');await p.waitForTimeout(250)}
  await p.waitForSelector('#quizDialog[open]');
  check('the quiz window ends with “Sonraki adıma geç”',(await p.textContent('#quizDialogDone'))==='Sonraki adıma geç');
  await p.click('#quizDialogDone');
  await p.waitForFunction(()=>flowTasks[flowIndex][0]==='note'&&!flowMoving);
  await p.fill('#note','Akşam seni arayacağım ♡');await p.click('#flowNext');
  await p.waitForFunction(()=>flowTasks[flowIndex][0]==='photo'&&!flowMoving&&!saving);
  await p.setInputFiles('#photoInput','/home/claude/test/photo.jpg');
  await p.waitForFunction(()=>!document.getElementById('framePhoto').hidden);
  await p.click('#flowNext');
  await p.waitForFunction(()=>flowTasks[flowIndex][0]==='sketch'&&!flowMoving&&!saving,null,{timeout:15000});
  const box=await p.locator('#paper').boundingBox();
  await p.mouse.move(box.x+box.width*.2,box.y+box.height*.3);await p.mouse.down();
  for(const [x,y] of [[.5,.7],[.8,.3]])await p.mouse.move(box.x+box.width*x,box.y+box.height*y,{steps:4});
  await p.mouse.up();
  await p.click('#flowNext');
  await p.waitForFunction(()=>flowTasks[flowIndex][0]==='song'&&!flowMoving&&!saving,null,{timeout:15000});
  check('six steps done: six hearts',await p.evaluate(()=>document.getElementById('journeyHearts').textContent==='♥ 6'));
  await p.fill('#song','https://youtu.be/abc123XYZ_-');await p.click('#flowNext');
  await p.waitForFunction(()=>document.getElementById('dayDone').open,null,{timeout:15000}).catch(()=>{});
  await p.waitForTimeout(400);
  const d=await p.evaluate(()=>({open:document.getElementById('dayDone').open,hearts:document.getElementById('doneHearts').textContent,streak:document.getElementById('doneStreak').textContent,bits:document.querySelectorAll('.confetti-bit').length,journey:document.body.classList.contains('journey')}));
  check('at the end: a celebration with the hearts and the streak',d.open&&d.hearts==='♥ 7 kalp topladın · yedi adımın hepsi!'&&/🔥/.test(d.streak)&&d.bits>20&&!d.journey,JSON.stringify(d));
  await p.click('#doneResponses');await p.waitForTimeout(800);
  check('“Yanıtlarımıza bak” shows today’s answers',await p.evaluate(()=>!document.getElementById('responsesPane').hidden&&document.getElementById('responseDay').value===today&&!document.getElementById('dayDone').open));
  check('once written, the answer cannot be edited on Yanıtlar either',await p.evaluate(()=>document.getElementById('responseEdit').hidden));
  await p.evaluate(()=>goToTask(2));await p.waitForTimeout(300);
  check('and the finished page stays locked: steps do not reopen, no “Geri”',await p.evaluate(()=>flowIndex===flowTasks.length&&document.getElementById('flowBack').hidden&&!document.getElementById('flowLocked').hidden&&!document.getElementById('todayPane').hidden));
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
