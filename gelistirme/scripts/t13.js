// Round 9–10: dark theme, opening without internet, upload progress, swiping the flow,
// "Seni bekleyenler" and stars on the album. Runs on the journal tour.js leaves behind.
const {chromium}=require('playwright');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
const post=(p,t)=>fetch('http://127.0.0.1:8787'+p,{method:'POST',body:t});
(async()=>{
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server','--unsafely-treat-insecure-origin-as-secure=http://gunluk.example:8765']});
  const errors=[];
  const site='http://gunluk.example:8765/cloud.html';
  async function phone(email,opts={}){
    const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true,...opts});
    const p=await c.newPage();p.on('pageerror',e=>errors.push(email+' '+e.message));
    await p.goto(site);await p.waitForFunction(()=>mediaReady);
    if(email){await p.fill('#authEmail',email);await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
      await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000})}
    await p.waitForTimeout(400);return p;
  }
  // ---------------- dark theme
  const L=await phone('');
  check('the theme switch sits beside where the bell goes, also on sign-in',await L.evaluate(()=>{const t=document.getElementById('themeToggle');return t.offsetWidth>=44&&t.nextElementSibling.id==='bell'&&document.documentElement.dataset.theme==='light'&&t.getAttribute('aria-pressed')==='false'}));
  const bgLight=await L.evaluate(()=>getComputedStyle(document.body).backgroundColor);
  await L.click('#themeToggle');await L.waitForTimeout(500);
  check('one tap turns the page dark',await L.evaluate(()=>document.documentElement.dataset.theme==='dark'&&document.getElementById('themeToggle').getAttribute('aria-pressed')==='true'&&localStorage.getItem('ikimize-ait-tema')==='dark'&&document.querySelector('meta[name=theme-color]').content==='#151017')&&(await L.evaluate(()=>getComputedStyle(document.body).backgroundColor))!==bgLight);
  await L.reload();
  check('and it stays dark from the very first paint',await L.evaluate(()=>document.documentElement.dataset.theme==='dark'));
  await L.click('#themeToggle');await L.waitForTimeout(300);
  check('a second tap brings the light back',await L.evaluate(()=>document.documentElement.dataset.theme==='light'&&localStorage.getItem('ikimize-ait-tema')==='light'));
  const D=await phone('',{colorScheme:'dark'});
  check('a phone set to dark starts dark when nothing was chosen',await D.evaluate(()=>document.documentElement.dataset.theme==='dark'));
  await D.context().close();await L.context().close();
  // ---------------- what is waiting, stars on the album (Ceren: Yaso left a drawing and answered)
  const C=await phone('ceren@test.local');
  await C.waitForFunction(()=>document.querySelectorAll('#waitingList .waiting-item').length>=2,null,{timeout:10000}).catch(()=>{});
  const waiting=await C.evaluate(()=>({shown:!document.getElementById('waiting').hidden,count:document.getElementById('waitingCount').textContent,items:[...document.querySelectorAll('#waitingList .waiting-item strong')].map(x=>x.textContent),above:document.getElementById('waiting').previousElementSibling.classList.contains('quote')&&document.querySelector('#todayPane .quote').previousElementSibling.classList.contains('hero')}));
  check('first screen: hero → word of the day → "Seni bekleyenler"',waiting.shown&&waiting.above,JSON.stringify(waiting));
  check('it lists the drawing to finish and the answered question',waiting.items.includes('Sevgilin bir çizime başladı')&&waiting.items.some(x=>/^Sevgilin bugün \d+ şey paylaştı$/.test(x))&&(waiting.count===String(waiting.items.length)||waiting.count===''),JSON.stringify(waiting));
  await C.click('#waitingList .waiting-item:has-text("çizime") button');
  check('"Tamamla" opens the drawing right there',await C.evaluate(()=>document.getElementById('relayDialog').open&&relayDraft.mode==='finish'));
  await C.keyboard.press('Escape');
  await C.click('#waitingList .waiting-item:has-text("şey paylaştı") button');await C.waitForTimeout(500);
  check('the surprise parcel’s “Devam et” takes you to your next step',await C.evaluate(()=>flowIndex===Math.max(0,completedTasks().findIndex(done=>!done))&&document.getElementById('dailyFlow').getBoundingClientRect().top<200));
  await C.click('#skyTab');await C.waitForTimeout(700);
  const star=C.locator('#collage .polaroid .star-toggle').first();
  check('every photo in the album has a star',await C.evaluate(()=>document.querySelectorAll('#collage .polaroid .star-toggle').length===document.querySelectorAll('#collage .polaroid').length&&document.querySelectorAll('#collage .polaroid').length>=8&&parseFloat(getComputedStyle(document.querySelector('#collage .star-toggle')).width)>=40));
  const before=await C.evaluate(()=>recordsOf('star').length);
  await star.scrollIntoViewIfNeeded();await star.click();
  await C.waitForFunction(n=>recordsOf('star').length===n+1,before,{timeout:8000}).catch(()=>{});
  check('one tap stars it, and it shows',await C.evaluate(n=>recordsOf('star').length===n+1&&document.querySelector('#collage .star-toggle.on')?.getAttribute('aria-pressed')==='true',before));
  await C.click('#responsesTab');await C.waitForTimeout(900);
  await C.click('#responseChips .day-chip:nth-child(2)');await C.waitForTimeout(300);
  check('on Yanıtlar a card under the answers opens the starring window',await C.evaluate(()=>{const pick=document.getElementById('starPick');return !pick.hidden&&pick.previousElementSibling.id==='responseMoments'&&document.querySelectorAll('#responseStars .star-tile').length>=2}));
  await C.click('#todayTab');
  // ---------------- swiping the flow
  await C.evaluate(()=>{goToTask(0);scrollTo(0,document.getElementById('dailyFlow').offsetTop)});await C.waitForTimeout(700);
  const cdp=await C.context().newCDPSession(C);
  const swipe=async(x0,x1,y=null)=>{const box=await C.evaluate(()=>{const r=document.querySelector('#dailyFlow [data-task]:not([hidden]) h3').getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2}});
    const yy=y??box.y;await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:x0,y:yy}]});
    for(let i=1;i<=6;i++)await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:x0+(x1-x0)*i/6,y:yy}]});
    await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await C.waitForTimeout(900)};
  check('a hint tells touch users they can swipe',await C.evaluate(()=>!document.getElementById('swipeHint').hidden));
  await swipe(320,60);
  check('swiping left without a mood does not skip ahead',await C.evaluate(()=>flowIndex===0));
  await C.click('[data-mood="mutlu"]');await C.waitForFunction(()=>completedTasks()[0]&&!saving);
  await swipe(320,60);
  check('with a mood chosen, swiping left goes to the next step',await C.evaluate(()=>flowIndex===1),await C.evaluate(()=>flowIndex));
  check('and the hint goes away once learned',await C.evaluate(()=>document.getElementById('swipeHint').hidden&&localStorage.getItem('ikimize-ait-kaydirma')==='1'));
  await swipe(60,330);
  check('swiping right goes back',await C.evaluate(()=>flowIndex===0));
  await swipe(320,300);
  check('a small drag is not a swipe',await C.evaluate(()=>flowIndex===0&&!document.querySelector('#dailyFlow [data-task]:not([hidden])').style.transform));
  // ---------------- upload progress
  const seen=[];
  await C.exposeFunction('noteBar',t=>seen.push(t));
  await C.evaluate(()=>new MutationObserver(()=>noteBar(document.getElementById('sendText').textContent+'|'+document.getElementById('sendBar').className+'|'+document.getElementById('sendBar').hidden)).observe(document.getElementById('sendBar'),{subtree:true,childList:true,characterData:true,attributes:true}));
  await C.evaluate(async()=>{const c=document.createElement('canvas');c.width=c.height=1200;const g=c.getContext('2d');for(let i=0;i<4000;i++){g.fillStyle=`hsl(${i%360},70%,50%)`;g.fillRect(Math.random()*1200,Math.random()*1200,20,20)}
    const blob=await new Promise(r=>c.toBlob(r,'image/jpeg',.95));await cloudPut({id:mediaKey('photo',today,role),kind:'photo',day:today,person:role,caption:'Test',blob})});
  check('sending a photo shows its progress, then "gönderildi"',seen.some(t=>/^Fotoğraf gönderiliyor/.test(t))&&seen.some(t=>t.startsWith('Fotoğraf gönderildi ✓|')&&t.includes('done')),JSON.stringify(seen.slice(-4)));
  check('the bar is out of the way of the bottom menu',await C.evaluate(()=>{const s=document.getElementById('sendBar').getBoundingClientRect(),n=document.querySelector('.top nav').getBoundingClientRect();return s.bottom<=n.top}));
  await C.waitForFunction(()=>document.getElementById('sendBar').hidden,null,{timeout:4000}).catch(()=>{});
  check('and it leaves by itself',await C.evaluate(()=>document.getElementById('sendBar').hidden));
  // ---------------- without internet
  await C.evaluate(()=>navigator.serviceWorker.ready);await C.waitForTimeout(500);
  await C.reload();await C.waitForFunction(()=>ready&&cloudStatus?.member,null,{timeout:15000});await C.waitForTimeout(600);
  const online=await C.evaluate(()=>({q:document.getElementById('question').textContent,rows:rows.length,album:document.querySelectorAll('#collage .polaroid').length}));
  await C.context().setOffline(true);
  await C.reload();
  await C.waitForFunction(()=>typeof ready!=='undefined'&&ready&&cloudStatus?.member,null,{timeout:15000}).catch(()=>{});
  await C.waitForTimeout(800);
  const off=await C.evaluate(()=>({q:document.getElementById('question').textContent,rows:rows.length,album:document.querySelectorAll('#collage .polaroid').length,bar:!document.getElementById('offlineBar').hidden,barText:document.getElementById('offlineText').textContent,error:document.getElementById('error').hidden?'':document.getElementById('error').textContent,gate:!document.getElementById('gate').hidden})).catch(e=>({crash:String(e)}));
  check('without internet the page still opens',!off.crash&&!off.gate,JSON.stringify(off));
  check('with the last journal: same question, same days, same photos',off.q===online.q&&off.rows===online.rows&&off.album===online.album&&off.album>0,JSON.stringify([online,off]));
  check('a calm note says it is offline, no red error',off.bar&&off.barText.startsWith('İnternet yok. Telefonundaki son hâli görüyorsun')&&!off.error,JSON.stringify(off));
  await C.click('#answerTab').catch(()=>{});
  const saveTry=await C.evaluate(async()=>{try{await save('answer','çevrimdışı deneme');return 'saved'}catch(e){return e.message}});
  check('saving while offline says so plainly',/İnternet yok|Sunucuya ulaşılamadı/.test(await C.evaluate(()=>document.getElementById('error').textContent+document.getElementById('status').textContent))||/İnternet yok/.test(saveTry),saveTry);
  await C.context().setOffline(false);
  await C.evaluate(()=>dispatchEvent(new Event('online')));
  await C.waitForFunction(()=>document.getElementById('offlineBar').hidden,null,{timeout:8000}).catch(()=>{});
  check('when the connection is back the note goes away by itself',await C.evaluate(()=>document.getElementById('offlineBar').hidden));
  // ---------------- dark theme passes the same screens without script errors
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
