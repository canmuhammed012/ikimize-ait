// Round 21–22: every day is a surprise until your own page is done; quiz results question by question.
// Runs on what tour.js leaves behind (Yaso has shared today; Ceren has not finished).
const {chromium}=require('playwright');
const finishDay=require('./finishday.js');
let failures=0;const check=(n,ok,x='')=>{if(!ok)failures++;console.log((ok?'PASS ':'FAIL ')+n+(!ok&&x?' — '+String(x).slice(0,300):''))};
const post=(p,t)=>fetch('http://127.0.0.1:8787'+p,{method:'POST',body:t});
const q=async t=>(await (await post('/__q',t)).json()).value;
const uid=email=>`(select id from auth.users where email='${email}')`;
const setQuiz=(email,choice)=>post('/__sql',`update public.ia_entries e set choice='${choice}' from public.ia_members m where m.user_id=${uid(email)} and e.space_id=m.space_id and e.person=m.person and e.day=public.ia_today();
  insert into public.ia_entries(space_id,day,person,choice) select space_id,public.ia_today(),person,'${choice}' from public.ia_members where user_id=${uid(email)} on conflict do nothing`);
(async()=>{
  const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--host-resolver-rules=MAP gunluk.example 127.0.0.1','--no-proxy-server']});
  const errors=[];
  const c=await b.newContext({viewport:{width:390,height:844},locale:'tr-TR',hasTouch:true,isMobile:true});
  await c.addInitScript(()=>{Object.defineProperty(Navigator.prototype,'webdriver',{get:()=>false});
    const d=new Date(),t=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
    localStorage.setItem('ikimize-ait-karsilama',t);localStorage.setItem('ikimize-ait-rozet-gordu','["*"]');localStorage.setItem('ikimize-ait-kapsul-gordu','{}')});
  await c.route('**/functions/v1/ia-notify',route=>route.fulfill({status:200,contentType:'application/json',body:'{}'}));
  await post('/__sql',`update public.ia_records set data=jsonb_set(data,'{opened}','true') where kind='capsule'`);
  await finishDay('yaso@test.local'); // Yaso has shared everything today, photo included
  const p=await c.newPage();p.on('pageerror',e=>errors.push(e.message));
  await p.goto('http://gunluk.example:8765/cloud.html');await p.waitForFunction(()=>mediaReady);
  await p.fill('#authEmail','ceren@test.local');await p.fill('#authPassword','deneme-parola-1');await p.click('#authSubmit');
  await p.waitForFunction(()=>ready&&cloudStatus?.member&&document.getElementById('gate').hidden,null,{timeout:15000});
  await p.waitForTimeout(1500);
  const closeAll=()=>p.evaluate(()=>{for(const d of document.querySelectorAll('dialog[open]'))d.close();badgeQueue=[]});
  await closeAll();
  // ---------------- before Ceren finishes: nothing of Yaso's day shows
  const before=await p.evaluate(()=>{
    const other=rows.find(r=>r.day===today&&!r.mine)||{};
    const photo=[...media.values()].find(x=>x.kind==='photo'&&x.day===today&&x.person!==role);
    renderWaiting();renderAlbum();
    return {done:pageDone(today,role),mood:other.mood,hasMood:other.hasMood,answer:other.answer,hasAnswer:other.hasAnswer,
      parcel:[...document.querySelectorAll('#waitingList .waiting-item strong')].map(x=>x.textContent).find(x=>/şey paylaştı/.test(x))||'',
      partnerAnswer:document.getElementById('partnerAnswer').textContent,photo:!!photo,
      inAlbum:!!photo&&!!document.querySelector('#collage [data-photo-id="'+CSS.escape(photo.id)+'"], #personalAlbum [data-photo-id="'+CSS.escape(photo.id)+'"]')};
  });
  check('Yaso’s mood and answer stay a surprise (the server keeps the words back)',!before.done&&before.mood===''&&before.hasMood===true&&before.answer===''&&before.hasAnswer===true,JSON.stringify(before));
  check('“Seni bekleyenler” shows one parcel: “Sevgilin bugün N şey paylaştı”',/^Sevgilin bugün \d+ şey paylaştı$/.test(before.parcel),before.parcel);
  check('the answer line says it opens when the day is done',before.partnerAnswer.includes('bugünün adımlarını bitirince'),before.partnerAnswer);
  check('today’s photo from Yaso is not in the album yet',before.photo&&!before.inAlbum,JSON.stringify(before));
  await closeAll();await p.evaluate(()=>tab(tabs.indexOf(document.getElementById('responsesTab'))));await p.waitForTimeout(400);
  await p.evaluate(()=>{document.getElementById('responseDay').value=today;renderResponses()});
  const resp=await p.evaluate(()=>[...document.querySelectorAll('#responseCards dd, #responseSharing dd, #responseMoments .moment-empty')].map(x=>x.textContent));
  check('Yanıtlar shows locks, not words',resp.some(x=>x.startsWith('🔒 Sürpriz'))&&!resp.some(x=>/Bali/.test(x)),JSON.stringify(resp));
  await p.evaluate(()=>tab(tabs.indexOf(document.getElementById('todayTab'))));
  // ---------------- the quiz: once both have played, results question by question
  await setQuiz('yaso@test.local','0131');await setQuiz('ceren@test.local','0120');
  const note=JSON.parse(await q(`delete from public.ia_notified where kind='quiz'; select public.ia_push_plan(${uid('yaso@test.local')},'quiz')::text`));
  check('playing the quiz tells the other one: “Quiz sonuçlarınız hazır!”',note.body==='Quiz sonuçlarınız hazır! Cevaplarınıza bakın 💞'&&note.tag==='quiz',JSON.stringify(note));
  await p.evaluate(async()=>{localStorage.removeItem('ikimize-ait-quiz-gordu');await refresh(false,true)});
  await p.waitForFunction(()=>document.getElementById('quizResult').open,null,{timeout:8000}).catch(()=>{});
  const steps=[];
  for(let i=0;i<5;i++){
    await p.waitForTimeout(i===0?700:400);
    steps.push(await p.evaluate(()=>({step:document.getElementById('qrStep').textContent,q:document.getElementById('qrQuestion').textContent,mine:document.getElementById('qrMine').textContent,theirs:document.getElementById('qrTheirs').textContent,
      verdict:document.getElementById('qrVerdict').textContent,broken:document.getElementById('qrHeart').classList.contains('broken')})));
    if(i===0)await p.screenshot({path:'/tmp/quiz-same.png'});
    if(i===2){await p.waitForTimeout(1300);await p.screenshot({path:'/tmp/quiz-broken.png'})}
    await p.click('#qrNext');
  }
  check('it opens by itself, question 1 of 4',steps[0].step==='1 / 4',JSON.stringify(steps[0]));
  check('the same answer: “Aynı cevap! 💞”, the heart beats',steps[0].verdict==='Aynı cevap! 💞'&&!steps[0].broken&&steps[1].verdict==='Aynı cevap! 💞',JSON.stringify(steps.slice(0,2)));
  check('a different answer: “Farklı cevap 💔”, the heart breaks',steps[2].verdict==='Farklı cevap 💔'&&steps[2].broken&&steps[2].mine!==steps[2].theirs,JSON.stringify(steps[2]));
  check('the guesses get their own step',steps[3].step==='4 / 4'&&steps[3].q.startsWith('Tahmin:')&&steps[3].verdict==='Bu sefer tutmadı 💔',JSON.stringify(steps[3]));
  check('then the score: 2 of 3 the same',steps[4].step==='Sonuç'&&steps[4].q==='3 sorudan 2 tanesinde aynı cevabı verdiniz.',JSON.stringify(steps[4]));
  await p.waitForTimeout(300);
  check('“Kapat ♡” closes it, and it is not shown again today',await p.evaluate(()=>!document.getElementById('quizResult').open&&localStorage.getItem('ikimize-ait-quiz-gordu')===today));
  // ---------------- Ceren finishes her page: the day opens
  await finishDay('ceren@test.local');
  await p.evaluate(async()=>{await refresh(false,true);while(pulling)await new Promise(r=>setTimeout(r,30));cloudPull();await new Promise(r=>setTimeout(r,300));while(pulling)await new Promise(r=>setTimeout(r,30))});
  await p.waitForFunction(()=>pageDone(today,role),null,{timeout:10000}).catch(()=>{});
  await p.evaluate(()=>{renderWaiting();renderAlbum()});
  await p.waitForFunction(()=>{const o=rows.find(r=>r.day===today&&!r.mine);return o&&o.answer},null,{timeout:10000}).catch(()=>{});
  const after=await p.evaluate(()=>{
    const other=rows.find(r=>r.day===today&&!r.mine)||{};
    const photo=[...media.values()].find(x=>x.kind==='photo'&&x.day===today&&x.person!==role);
    renderAlbum();
    return {mood:other.mood,answer:other.answer,partnerAnswer:document.getElementById('partnerAnswer').textContent,
      inAlbum:!!photo&&!!document.querySelector('[data-photo-id="'+CSS.escape(photo.id)+'"]'),
      parcel:[...document.querySelectorAll('#waitingList .waiting-item strong')].some(x=>/şey paylaştı/.test(x.textContent))};
  });
  check('once her page is done, Yaso’s day opens: mood and answer',after.mood!==''&&after.answer!==''&&after.partnerAnswer.startsWith('Sevgilinin cevabı: '),JSON.stringify(after));
  check('…the photo joins the album, and the parcel is gone',after.inAlbum&&!after.parcel,JSON.stringify(after));
  check('no script errors',errors.length===0,errors.join(' | '));
  await b.close();
  console.log(failures?failures+' FAILURES':'ALL PASSED');
})().catch(e=>{console.log('CRASH',e);process.exit(1)});
