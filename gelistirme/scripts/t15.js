// Round 12: starring in its own window, "Oku" goes to the answers, and the icon number
// drops to zero once you have looked. Runs on what tour.js leaves behind.
const {chromium}=require('playwright');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
(async()=>{
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[];
  async function phone(email){
    const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true});
    await c.addInitScript(()=>{window.__badges=[];navigator.setAppBadge=n=>{__badges.push(n);return Promise.resolve()};navigator.clearAppBadge=()=>{__badges.push(0);return Promise.resolve()}});
    await c.route('**/functions/v1/ia-notify',route=>route.fulfill({status:200,contentType:'application/json',body:'{}'}));
    const p=await c.newPage();p.on('pageerror',e=>errors.push(email+' '+e.message));
    await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
    await p.fill('#authEmail',email);await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
    await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
    await p.waitForTimeout(600);return p;
  }
  const sync=p=>p.evaluate(async()=>{await refresh(false,true);await new Promise(r=>setTimeout(r,80));while(pulling)await new Promise(r=>setTimeout(r,30));cloudPull();await new Promise(r=>setTimeout(r,120));while(pulling)await new Promise(r=>setTimeout(r,30))});
  const badge=p=>p.evaluate(()=>__badges.at(-1));
  for(const who of ['ceren@test.local','yaso@test.local'])await require('./finishday.js')(who); // both pages done: every day is open
  const C=await phone('ceren@test.local');
  // ---------------- the icon number
  const startCount=await C.evaluate(()=>Number(document.getElementById('waitingCount').textContent||0));
  await C.waitForTimeout(2000);
  check('looking at “Seni bekleyenler” for a moment clears the icon number',startCount>0&&await badge(C)===0,JSON.stringify([startCount,await C.evaluate(()=>__badges)]));
  check('the list itself still shows what is left to do, the red number goes',await C.evaluate(()=>document.querySelectorAll('#waitingList .waiting-item').length>0&&document.getElementById('waitingCount').hidden));
  const Y=await phone('yaso@test.local');
  await Y.evaluate(()=>{markAnswersRead();renderWaiting()});await Y.waitForTimeout(2200);
  await Y.click('#skyTab');await Y.waitForTimeout(600);
  await C.evaluate(()=>save('note','Akşam görüşelim mi?'));await C.waitForFunction(()=>!saving);
  await sync(Y);await Y.waitForTimeout(300);
  check('something new while you are elsewhere counts as 1',await badge(Y)===1,JSON.stringify(await Y.evaluate(()=>__badges)));
  await Y.click('#todayTab');await Y.evaluate(()=>scrollTo(0,0));await Y.waitForTimeout(2000);
  check('and goes back to 0 once you see it',await badge(Y)===0);
  await C.evaluate(()=>save('note','Akşam görüşelim mi? ♡'));await C.waitForFunction(()=>!saving);
  await Y.click('#profileTab');await Y.waitForTimeout(300);await sync(Y);
  check('again 1…',await badge(Y)===1);
  await Y.click('#bell');await Y.waitForTimeout(500);
  check('…and opening the bell also counts as seen',await badge(Y)===0);
  await Y.keyboard.press('Escape');
  await Y.evaluate(()=>{badgeShown=-1;renderWaiting()});await Y.waitForTimeout(200);
  check('it stays 0 after the page refreshes its list',await badge(Y)===0);
  // ---------------- "İkinizin cevabı hazır · Oku"
  await C.evaluate(()=>save('answer','Gece yarısı patlamış mısır.'));await C.waitForFunction(()=>!saving);
  await C.evaluate(()=>{localStorage.removeItem('ikimize-ait-okundu');renderWaiting();scrollTo(0,0)});await C.waitForTimeout(700);
  const read=C.locator('#waitingList .waiting-item:has-text("İkinizin cevabı hazır") button');
  check('both answered: “İkinizin cevabı hazır” with “Oku”',await read.count()===1);
  await read.click();await C.waitForTimeout(1000);
  const after=await C.evaluate(()=>({pane:!document.getElementById('responsesPane').hidden,dialog:document.getElementById('starDialog').open,day:document.getElementById('responseDay').value===today,
    cards:document.querySelectorAll('#responseCards .response-value').length,bar:!!document.getElementById('starBar'),pickBelow:document.getElementById('starPick').getBoundingClientRect().top>document.getElementById('responseCards').getBoundingClientRect().bottom}));
  check('“Oku” opens the two answers, no starring screen in the way',after.pane&&!after.dialog&&after.day&&after.cards===2&&!after.bar&&after.pickBelow,JSON.stringify(after));
  await C.click('#todayTab');await C.waitForTimeout(600);
  check('once read, it leaves “Seni bekleyenler”',await C.evaluate(()=>![...document.querySelectorAll('#waitingList strong')].some(x=>x.textContent==='İkinizin cevabı hazır')));
  // ---------------- the starring window
  await C.click('#responsesTab');await C.waitForTimeout(900);
  const pick=await C.evaluate(()=>({shown:!document.getElementById('starPick').hidden,text:document.getElementById('starPick').textContent}));
  check('under the answers: a quiet “Bu günden anı seç” card',pick.shown&&pick.text.includes('Bu günden anı seç'),JSON.stringify(pick));
  await C.click('#starPick');await C.waitForTimeout(700);
  const win=await C.evaluate(()=>({open:document.getElementById('starDialog').open,tiles:[...document.querySelectorAll('#responseStars .star-tile')].map(t=>t.className+'|'+t.querySelector('.star-tile-label').textContent),
    text:[...document.querySelectorAll('#responseStars .star-tile-text')].map(t=>t.textContent),imgs:document.querySelectorAll('#responseStars .star-tile-img').length,focus:document.activeElement.classList.contains('star-tile')}));
  check('it opens a window with the answers themselves and the pictures',win.open&&win.text.includes('“Gece yarısı patlamış mısır.”')&&win.text.length===2&&win.focus,JSON.stringify(win));
  const before=await C.evaluate(()=>recordsOf('star').length);
  await C.click('#responseStars .star-tile.star-answer >> nth=1');
  await C.waitForFunction(n=>recordsOf('star').length===n+1,before,{timeout:8000}).catch(()=>{});
  check('tap to star: the window stays open and marks it ★',await C.evaluate(n=>recordsOf('star').length===n+1&&document.getElementById('starDialog').open&&document.querySelectorAll('#responseStars .star-tile.on').length>=1&&document.getElementById('starStatus').textContent==='Anılarınıza eklendi ★',before));
  check('the focus stays on the tile you tapped',await C.evaluate(()=>document.activeElement?.dataset?.star?.endsWith('/answer')));
  await C.click('#starDone');await C.waitForTimeout(300);
  check('“Bitti” closes it and the card says how many are starred',await C.evaluate(()=>!document.getElementById('starDialog').open&&/\d+ yıldızlı anı/.test(document.getElementById('starPickCount').textContent)&&document.activeElement.id==='starPick'));
  await C.click('#responseChips .day-chip:nth-child(2)');await C.waitForTimeout(400);
  await C.click('#starPick');await C.waitForTimeout(600);
  check('on a day with photos and drawings, the window shows them as pictures',await C.evaluate(()=>document.querySelectorAll('#responseStars .star-tile-img').length>=2&&[...document.querySelectorAll('#responseStars .star-tile-img')].every(i=>i.complete&&i.naturalWidth>0)));
  await C.keyboard.press('Escape');await C.waitForTimeout(200);
  check('Escape closes it too',await C.evaluate(()=>!document.getElementById('starDialog').open));
  await C.click('#skyTab');await C.waitForTimeout(900);
  check('the starred answer is on the Gökyüzü timeline',await C.evaluate(()=>[...document.querySelectorAll('#favoriteList .memory-item')].some(x=>x.textContent.includes('Seninle Bali’de bir sabah'))));
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
